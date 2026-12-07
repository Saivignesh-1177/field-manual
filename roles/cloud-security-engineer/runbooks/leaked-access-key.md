# Runbook: leaked cloud access key or secret

Contain and scope a leaked AWS access key, Azure service principal secret / certificate, or storage account key.
Use when: GitHub secret scanning, AWS (quarantine policy or abuse email), a researcher, or an internal scan reports a cloud credential in code, logs, tickets or chat.

ATT&CK: T1552.001 (Credentials in Files), T1078.004 (Valid Accounts: Cloud Accounts), T1098.001 (Additional Cloud Credentials), T1496 (Resource Hijacking). Controls: NIST IA-5, AC-2, IR-4, AU-6; FSBP IAM.3; MCSB IM-3.

## Trigger
- `AWSCompromisedKeyQuarantineV2` (or later version) managed policy auto-attached to an IAM user by AWS
- GitHub secret scanning alert, push protection bypass, or trufflehog / gitleaks hit
- Unexpected usage: GuardDuty `UnauthorizedAccess:IAMUser/MaliciousIPCaller`, `CredentialAccess:IAMUser/AnomalousBehavior` or `Discovery:IAMUser/AnomalousBehavior`, crypto-mining findings, billing spike

## Preconditions
- Ticket open, SOC informed. Treat as compromised the moment it was public, even if "only for a minute" (scrapers find keys in GitHub in seconds)
- AWS: role with `iam:*AccessKey*`, `iam:AttachUserPolicy`, `cloudtrail:LookupEvents`; Azure: Application Administrator (PIM) or owner of the app registration
- Know who consumes the credential (ask the repo owner) so you can plan the replacement

## Steps

### 1. Identify the credential (5 min)
AWS:
```bash
aws sts get-caller-identity   # run with YOUR credentials; never authenticate with the leaked key
aws iam list-users --query "Users[].UserName" --output text | tr '\t' '\n' | while read u; do aws iam list-access-keys --user-name "$u" --query "AccessKeyMetadata[?AccessKeyId=='<AKIA...>'].[UserName,Status,CreateDate]" --output text; done
aws iam get-access-key-last-used --access-key-id <AKIA...>
```
Azure (secret value leaks usually come with the client ID nearby):
```bash
az ad app show --id <app-id> --query "{name:displayName,objectId:id}"
az ad app credential list --id <app-id> --query "[].{keyId:keyId,hint:hint,end:endDateTime}" -o table   # 'hint' = first characters of the secret
az role assignment list --assignee <app-id> --all -o table      # what the SP can touch
```

### 2. Contain (do this before scoping)
AWS, dry-run is step 1. Then:
```bash
# ⚠️ stops the key everywhere, reversible
aws iam update-access-key --user-name <user> --access-key-id <AKIA...> --status Inactive
# ⚠️ deny all for the user, also blocks STS sessions already minted with GetSessionToken (they inherit user policy)
aws iam attach-user-policy --user-name <user> --policy-arn arn:aws:iam::aws:policy/AWSDenyAll
```
If the key was used to assume roles (`AssumeRole` calls in CloudTrail), revoke those role sessions: in the console use the role's "Revoke active sessions", which adds an inline deny on `aws:TokenIssueTime` older than now.

Azure:
```bash
# ⚠️ removes the leaked secret, apps using it break until updated
az ad app credential delete --id <app-id> --key-id <key-id>
```
```powershell
# Graph equivalent
Remove-MgApplicationPassword -ApplicationId <app-object-id> -KeyId <key-id>
```
Access tokens already issued to the SP stay valid until expiry (usually up to about 1 hour). If activity is ongoing, also disable the service principal:
```powershell
# ⚠️ stops every sign-in for this SP
Update-MgServicePrincipal -ServicePrincipalId <sp-object-id> -AccountEnabled:$false
```
Storage account key:
```bash
# ⚠️ invalidates the key and every SAS signed with it
az storage account keys renew -n <account> -g <rg> --key <primary|secondary>
```

### 3. Remove the secret from the source
Follow [secret committed to git](../../security-engineer/runbooks/secret-committed-to-git.md). Rotation comes first; history rewrite is cleanup, not containment.

### 4. Scope activity
AWS: CloudTrail event history (90 days, per region):
```bash
for r in $(aws ec2 describe-regions --query "Regions[].RegionName" --output text); do
  aws cloudtrail lookup-events --region "$r" --lookup-attributes AttributeKey=AccessKeyId,AttributeValue=<AKIA...> --max-results 50 --query "Events[].[EventTime,EventName,EventSource]" --output text
done
```
Sentinel, across all accounts and beyond 90 days:
```kql
AWSCloudTrail
| where UserIdentityAccessKeyId == "<AKIA...>" or (EventName == "AssumeRole" and RequestParameters has "<user>")
| summarize calls=count(), first=min(TimeGenerated), last=max(TimeGenerated), errors=countif(isnotempty(ErrorCode)) by EventName, SourceIpAddress, UserAgent, RecipientAccountId
| order by first asc
```
Look for persistence and abuse: `CreateUser`, `CreateAccessKey`, `CreateLoginProfile`, `AttachUserPolicy`, `PutUserPolicy`, `CreateRole`, `UpdateAssumeRolePolicy`, `RunInstances` in unusual regions, `GetSecretValue`, `GetObject` bursts, `CreateFunction`, `PutBucketPolicy`.

Azure:
```kql
AADServicePrincipalSignInLogs
| where TimeGenerated > ago(30d) and AppId == "<app-id>"
| summarize signins=count(), ips=make_set(IPAddress, 50) by ResultType, ResourceDisplayName

AzureActivity
| where TimeGenerated > ago(30d) and Caller in ("<app-id>", "<sp-object-id>")   // Caller can hold either GUID
| summarize count() by OperationNameValue, CallerIpAddress

AuditLogs
| where TimeGenerated > ago(30d) and tostring(InitiatedBy.app.appId) == "<app-id>"
| project TimeGenerated, OperationName, TargetResources
```
Compare source IPs against known CI runners, offices and VPC NAT addresses.

### 5. Eradicate persistence
For every resource created or changed by the attacker: list it, snapshot it as evidence, then remove it with the owner. Typical items: new IAM users / keys, new app credentials or federated credentials, new role assignments, EC2 / VM instances, Lambda functions, modified trust policies.

### 6. Replace the credential properly
| Old pattern | Replace with |
|---|---|
| IAM user key in CI | OIDC role for GitHub Actions / GitLab / Azure DevOps |
| IAM user key on server | Instance profile / IRSA / EKS Pod Identity / IAM Roles Anywhere |
| SP client secret in CI | Federated identity credential |
| SP secret in app | Managed identity |
| Storage key | Entra auth with RBAC, then `--allow-shared-key-access false` |

If a new long-lived key is unavoidable, store it in a vault, rotate within 90 days (suggested default, tune to your environment), and raise an [exception](../templates/exception-request.md).

## Verification
- `get-access-key-last-used` shows no use after containment time; CloudTrail shows `InvalidClientTokenId` errors only (attacker still trying)
- Entra SP sign-in logs show failures `7000215` (invalid secret) or disabled-SP errors after containment
- Workloads that used the credential run on the replacement
- No unexplained resources remain (compare Resource Graph / Config before and after)

## Rollback
- AWS key: `aws iam update-access-key --status Active` only if the leak is proven false (key never public). Detach `AWSDenyAll` only after rotation.
- Azure SP: `Update-MgServicePrincipal -AccountEnabled:$true` after the leaked secret is gone and a new one is issued.

## Evidence to keep
- Where the key was exposed (URL, commit SHA, timestamp) and when first public
- Containment timestamps and commands run
- CloudTrail / sign-in exports with query text
- List of attacker-created resources and their disposition
- Cost impact if resources were abused (Cost Explorer / Cost Management export)
