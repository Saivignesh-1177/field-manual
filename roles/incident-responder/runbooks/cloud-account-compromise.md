---
title: Cloud Account Compromise (AWS and Azure)
role: incident-responder
type: runbook
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Cloud Account Compromise (AWS and Azure)

Contains a compromised cloud identity, finds the persistence it created, and restores control without losing evidence.

Use when: a cloud principal (IAM user, role, Entra user, service principal or managed identity) is being used by someone who should not have it.

ATT&CK: T1078.004 Valid Accounts: Cloud Accounts, T1098.001 Additional Cloud Credentials, T1136.003 Create Account: Cloud Account, T1496 Resource Hijacking, T1562.008 Disable or Modify Cloud Logs.

## Trigger

- GuardDuty, Defender for Cloud or Entra ID Protection finding on a principal.
- Sign-ins or API calls from unexpected networks, new access keys or credentials nobody requested.
- Unexpected compute, IAM changes or logging changes.

## Preconditions

- IR role or break-glass access in the affected AWS account or Azure tenant, tested this month.
- Evidence store outside the affected account or tenant.
- You have confirmed your own context (`aws sts get-caller-identity`, `az account show`, `Get-MgContext`).

## Steps: AWS

1. Identify the principal and the keys. Record the access key ID and the source IP from the finding.

   ```bash
   aws iam get-access-key-last-used --access-key-id <access-key-id>
   aws iam list-access-keys --user-name <user-name>
   aws iam list-attached-user-policies --user-name <user-name>
   aws iam list-user-policies --user-name <user-name>
   ```

   If AWS already attached a managed policy named `AWSCompromisedKeyQuarantine` with a version suffix (current: `AWSCompromisedKeyQuarantineV3`; older accounts may show `V2`), the key was found public; treat it as compromised and continue. Do not detach it until the key is deleted and the AWS support case says so.
2. Preserve. Export what the key and user did (management events, 90 days):

   ```bash
   aws cloudtrail lookup-events --lookup-attributes AttributeKey=AccessKeyId,AttributeValue=<access-key-id> \
     --start-time <yyyy-mm-ddThh:mm:ssZ> --output json > ir-<case-id>-ct-key.json
   sha256sum ir-<case-id>-ct-key.json
   ```

   For longer windows or data events, query the organization trail in CloudTrail Lake or Athena. Snapshot any instance the attacker launched or touched before stopping it:

   ```bash
   aws ec2 create-snapshot --volume-id <volume-id> --description "IR-<case-id>"
   ```

3. ⚠️ Contain the user (reversible; breaks every legitimate consumer of the user's keys):

   ```bash
   aws iam attach-user-policy --user-name <user-name> --policy-arn arn:aws:iam::aws:policy/AWSDenyAll
   aws iam update-access-key --user-name <user-name> --access-key-id <access-key-id> --status Inactive
   ```

   Repeat for every key on the user. AWSDenyAll also stops any session credentials the attacker derived from the user via `GetSessionToken`.
4. ⚠️ Contain roles the attacker assumed (preview existing inline policies first with `aws iam list-role-policies --role-name <role-name>`). Write a deny for sessions issued before now (same as console **Revoke active sessions**):

   ```bash
   aws iam put-role-policy --role-name <role-name> --policy-name AWSRevokeOlderSessions --policy-document file://revoke.json
   ```

   `revoke.json` is in the [cheatsheet](../cheatsheet.md). Legitimate workloads will get new credentials on their next refresh.
5. Hunt persistence. Run one lookup per event name over the incident window:

   ```bash
   for e in CreateUser CreateAccessKey CreateLoginProfile UpdateLoginProfile AttachUserPolicy PutUserPolicy \
            CreateRole UpdateAssumeRolePolicy AttachRolePolicy PutRolePolicy ImportKeyPair \
            CreateFunction20150331 StopLogging DeleteTrail PutBucketPolicy; do
     aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=$e \
       --start-time <yyyy-mm-ddThh:mm:ssZ> --query "Events[].[EventTime,Username,EventName]" --output text
   done
   ```

   Lookup events is per region; repeat with `--region` for every enabled region. Each new principal found goes back through steps 3 and 4.
6. Check data access: S3 data events (if enabled) for `GetObject` and `ListBucket` by the attacker's principals. If data events were off, record that as a gap; it limits what you can tell counsel.
7. ⚠️ Eradicate after evidence is saved. Read first, then delete what the attacker created:

   ```bash
   aws iam list-access-keys --user-name <attacker-created-user>
   # then, after IC approval:
   aws iam delete-access-key --user-name <attacker-created-user> --access-key-id <access-key-id>
   ```

   Terminate attacker instances only after snapshots complete (`aws ec2 describe-snapshots --snapshot-ids <snapshot-id>` shows `completed`).
8. Recover: issue new credentials for the legitimate principal (prefer a role with federation over a new long-lived key), update consumers, then detach AWSDenyAll.

## Steps: Azure and Entra ID

1. Identify the identity and scope. In Sentinel:

   ```kusto
   SigninLogs
   | where TimeGenerated > ago(14d) and UserPrincipalName =~ "<upn>"
   | summarize Count = count(), First = min(TimeGenerated), Last = max(TimeGenerated) by IPAddress, AppDisplayName, ResultType
   ```

   For service principals use `AADServicePrincipalSignInLogs` (filter on `ServicePrincipalId`).
2. Preserve: export the query results above, the `AuditLogs` and `AzureActivity` queries below, and snapshot any VM disk the attacker touched:

   ```bash
   az snapshot create --resource-group <rg> --name ir-<case-id>-<vm> --source <disk-id>
   ```

3. ⚠️ Contain the user (record prior state first: `Get-MgUser -UserId <upn> -Property AccountEnabled`):

   ```powershell
   Connect-MgGraph -Scopes "User.ReadWrite.All","User.RevokeSessions.All","UserAuthenticationMethod.Read.All"
   Update-MgUser -UserId <upn> -AccountEnabled:$false
   Revoke-MgUserSignInSession -UserId <upn>
   ```

   For a service principal: `Update-MgServicePrincipal -ServicePrincipalId <sp-object-id> -AccountEnabled:$false`, then review its credentials with `az ad sp credential list --id <app-id>`.
4. Hunt directory persistence:

   ```kusto
   AuditLogs
   | where TimeGenerated > ago(14d)
   | where OperationName has_any ("security info", "Add service principal credentials", "Update application", "Add member to role", "Consent to application", "Add owner to")
   | extend Actor = tostring(InitiatedBy.user.userPrincipalName)
   | project TimeGenerated, OperationName, Actor, TargetResources, Result
   ```

   ```powershell
   Get-MgUserAuthenticationMethod -UserId <upn>   # remove methods the attacker registered, in the Entra admin center
   ```

5. Hunt Azure control plane persistence:

   ```kusto
   AzureActivity
   | where TimeGenerated > ago(14d) and Caller =~ "<upn-or-object-id>"
   | where OperationNameValue has_any ("ROLEASSIGNMENTS/WRITE", "VIRTUALMACHINES/WRITE", "RUNCOMMAND", "LISTKEYS", "AUTOMATIONACCOUNTS", "DIAGNOSTICSETTINGS/DELETE")
   | project TimeGenerated, OperationNameValue, ActivityStatusValue, _ResourceId, CallerIpAddress
   ```

   ```bash
   az role assignment list --assignee <upn-or-object-id> --all --output table
   ```

6. ⚠️ Eradicate: remove role assignments, app credentials and consents the attacker added, after the export is saved and IC approves. Rotate storage account keys if `listKeys` appeared.
7. Recover: password reset, MFA re-registration with a Temporary Access Pass issued after identity verification, re-enable the account, watch sign-ins for 72 hours.

## Verification

- AWS: no successful API calls from the attacker IPs or keys after containment time in a fresh CloudTrail query.
- Azure: no successful sign-ins for the identity from attacker IPs after revocation; `AuditLogs` shows no new persistence after containment.
- Every new principal or credential found in persistence hunting is contained or removed.

## Rollback

- AWS: `aws iam detach-user-policy --user-name <user-name> --policy-arn arn:aws:iam::aws:policy/AWSDenyAll`; `aws iam update-access-key ... --status Active` only if the key was proven not leaked. Delete the `AWSRevokeOlderSessions` inline policy once the window has passed.
- Azure: `Update-MgUser -UserId <upn> -AccountEnabled:$true`.

## Evidence to keep

- CloudTrail, SigninLogs, AuditLogs and AzureActivity exports with hashes.
- Snapshot IDs, source volumes, owning accounts.
- List of persistence found and removed, with times.

## Escalate when

- The principal had organization-level or tenant-wide admin (Organizations management account, Global Administrator, Privileged Role Administrator): Sev 1.
- `StopLogging`, `DeleteTrail` or diagnostic setting deletes appear: assume blind spots and widen scope.
- Data events show reads of buckets or storage holding personal or customer data: open the [notification decision record](../templates/notification-decision-record.md).
