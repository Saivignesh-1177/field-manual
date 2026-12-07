# Cloud Security Engineer cheatsheet

The commands and queries used most for posture, exposure and containment across Azure, AWS and Microsoft 365.
Use when: you need the exact line now. Every line is read-only unless marked ⚠️. Replace `<placeholders>`.

## 0. Context and identity
```bash
az account show -o table                                   # which tenant/subscription am I acting in
az account list --query "[].{name:name,id:id,tenant:tenantId}" -o table   # every subscription you can see
aws sts get-caller-identity                                # which account/role the CLI is using
aws organizations list-accounts --query "Accounts[].[Id,Name,Status]" --output table   # all accounts (from mgmt or delegated admin)
```
```powershell
Connect-MgGraph -Scopes "Directory.Read.All","Policy.Read.All","AuditLog.Read.All","RoleManagement.Read.Directory"
Get-MgContext | Select-Object Account, TenantId, Scopes    # confirm tenant and granted scopes
```

## 1. Inventory and exposure (Azure Resource Graph)
Needs the `resource-graph` extension: `az extension add --name resource-graph`.
```bash
# Storage accounts allowing public blob access or public network access
az graph query -q "resources | where type =~ 'microsoft.storage/storageaccounts' | project name, resourceGroup, subscriptionId, publicBlob=properties.allowBlobPublicAccess, publicNet=properties.publicNetworkAccess, sharedKey=properties.allowSharedKeyAccess" --first 1000 -o table

# NSG rules allowing 22/3389 from any source
az graph query -q "resources | where type =~ 'microsoft.network/networksecuritygroups' | mv-expand r=properties.securityRules | where r.properties.direction=='Inbound' and r.properties.access=='Allow' and r.properties.sourceAddressPrefix in ('*','0.0.0.0/0','Internet') | where r.properties.destinationPortRange in ('22','3389','*') | project nsg=name, rule=r.name, port=r.properties.destinationPortRange, subscriptionId" -o table

# Public IPs and what they are attached to
az graph query -q "resources | where type =~ 'microsoft.network/publicipaddresses' | project name, ip=properties.ipAddress, attachedTo=properties.ipConfiguration.id, subscriptionId" -o table

# Key vaults without purge protection
az graph query -q "resources | where type =~ 'microsoft.keyvault/vaults' | where isnull(properties.enablePurgeProtection) or properties.enablePurgeProtection == false | project name, resourceGroup, subscriptionId" -o table

# Count of resources missing an owner tag (routing depends on it)
az graph query -q "resources | where isnull(tags['owner']) | summarize count() by type | order by count_ desc" -o table
```

## 2. Inventory and exposure (AWS)
```bash
aws s3control get-public-access-block --account-id <account-id>          # account-level S3 BPA (FSBP S3.1)
aws s3api get-bucket-policy-status --bucket <bucket>                        # IsPublic true/false from policy
aws s3api get-public-access-block --bucket <bucket>                         # bucket-level BPA (FSBP S3.8)
aws s3api get-bucket-acl --bucket <bucket>                                  # look for AllUsers / AuthenticatedUsers grantees
aws ec2 describe-security-groups --filters Name=ip-permission.cidr,Values=0.0.0.0/0 --query "SecurityGroups[].[GroupId,GroupName,VpcId]" --output table
aws ec2 describe-instances --query "Reservations[].Instances[?MetadataOptions.HttpTokens!='required'].[InstanceId]" --output text   # IMDSv1 still allowed
aws accessanalyzer list-analyzers                                           # confirm an ORGANIZATION analyzer exists
aws accessanalyzer list-findings-v2 --analyzer-arn <analyzer-arn> --filter '{"status":{"eq":["ACTIVE"]}}'   # external access findings
```

## 3. Identity hygiene
```bash
# Azure: privileged RBAC at any scope you can read
az role assignment list --all --include-inherited --query "[?roleDefinitionName=='Owner' || roleDefinitionName=='User Access Administrator' || roleDefinitionName=='Contributor'].{who:principalName,type:principalType,role:roleDefinitionName,scope:scope}" -o table
az role assignment list --assignee <object-id> --all -o table             # everything one principal holds

# Azure app registrations: credentials by expiry
az ad app credential list --id <app-id> --query "[].{keyId:keyId,end:endDateTime,name:displayName}" -o table

# AWS: credential report (access key age, MFA, password last used)
aws iam generate-credential-report
aws iam get-credential-report --query Content --output text | base64 -d > cred-report.csv
aws iam list-access-keys --user-name <user>
aws iam get-access-key-last-used --access-key-id <AKIA...>
# Unused services for a role (drives least privilege)
aws iam generate-service-last-accessed-details --arn arn:aws:iam::<account-id>:role/<role>
aws iam get-service-last-accessed-details --job-id <job-id> --query 'ServicesLastAccessed[?LastAuthenticated==`null`].ServiceNamespace'
aws iam list-entities-for-policy --policy-arn arn:aws:iam::aws:policy/AdministratorAccess   # who has full admin (FSBP IAM.1 context)
```
```powershell
# Entra: active members of privileged directory roles
Get-MgRoleManagementDirectoryRoleAssignment -All -ExpandProperty Principal |
  Select-Object @{n='Role';e={$_.RoleDefinitionId}}, @{n='Principal';e={$_.Principal.AdditionalProperties.displayName}}, DirectoryScopeId
# Apps with client secrets (prefer certs or federated credentials)
Get-MgApplication -All -Property DisplayName,AppId,PasswordCredentials |
  Where-Object { $_.PasswordCredentials.Count -gt 0 } |
  Select-Object DisplayName, AppId, @{n='SecretEnds';e={($_.PasswordCredentials.EndDateTime | Sort-Object)[-1]}}
# Conditional access state
Get-MgIdentityConditionalAccessPolicy -All | Select-Object DisplayName, State | Sort-Object State
# Tenant authorization policy (user consent, guest settings)
Get-MgPolicyAuthorizationPolicy | Select-Object -ExpandProperty DefaultUserRolePermissions
```

## 4. Posture tools
```bash
az security pricing list --query "value[].{plan:name,tier:pricingTier}" -o table      # Defender plans per subscription
az security secure-scores list -o table
az policy state summarize --query "results.{nonCompliantResources:nonCompliantResources,nonCompliantPolicies:nonCompliantPolicies}"
az policy state list --filter "complianceState eq 'NonCompliant'" --query "[].{policy:policyDefinitionName,resource:resourceId}" --top 50 -o table

aws securityhub get-enabled-standards --query "StandardsSubscriptions[].StandardsArn"
aws securityhub get-findings --filters '{"SeverityLabel":[{"Value":"CRITICAL","Comparison":"EQUALS"}],"RecordState":[{"Value":"ACTIVE","Comparison":"EQUALS"}],"WorkflowStatus":[{"Value":"NEW","Comparison":"EQUALS"}]}' --query "Findings[].[Title,Resources[0].Id,AwsAccountId]" --output table
aws guardduty list-detectors
aws configservice describe-compliance-by-config-rule --compliance-types NON_COMPLIANT --query "ComplianceByConfigRules[].ConfigRuleName"
```

## 5. IaC and policy-as-code
```bash
checkov -d . --framework terraform --compact --quiet          # failed checks only
checkov -d . --check CKV_AWS_20,CKV_AZURE_59 --compact        # run named checks only (S3 public ACL, storage public network)
trivy config --severity HIGH,CRITICAL .                       # misconfig scan of terraform, k8s, Dockerfiles
terraform plan -out tf.plan && terraform show -json tf.plan > plan.json && checkov -f plan.json   # scan the plan, not just source
az policy definition create --name <name> --rules policy.rules.json --params policy.params.json --mode All --management-group <mg-id>
aws organizations list-policies --filter SERVICE_CONTROL_POLICY --query "Policies[].[Id,Name]" --output table
aws organizations list-targets-for-policy --policy-id <p-id>
```

## 6. Kubernetes (AKS / EKS)
```bash
kubectl auth can-i --list --as=system:serviceaccount:<ns>:<sa>      # what a service account can do
kubectl get clusterrolebindings -o json | jq -r '.items[] | select(.roleRef.name=="cluster-admin") | .metadata.name + " -> " + ([.subjects[]?.name] | join(","))'
kubectl get ns -L pod-security.kubernetes.io/enforce                  # Pod Security admission level per namespace
az aks show -g <rg> -n <cluster> --query "{private:apiServerAccessProfile.enablePrivateCluster,aadRbac:aadProfile.enableAzureRbac,localAccounts:disableLocalAccounts}"
aws eks describe-cluster --name <cluster> --query "cluster.{public:resourcesVpcConfig.endpointPublicAccess,cidrs:resourcesVpcConfig.publicAccessCidrs,auth:accessConfig.authenticationMode}"
```

## 7. KQL (Sentinel / Log Analytics)
```kql
// Role assignment writes in last 7 days (who granted what)
AzureActivity
| where TimeGenerated > ago(7d)
| where OperationNameValue =~ "MICROSOFT.AUTHORIZATION/ROLEASSIGNMENTS/WRITE" and ActivityStatusValue =~ "Success"
| project TimeGenerated, Caller, CallerIpAddress, _ResourceId

// Anonymous reads against blob storage (needs diagnostic settings on the account)
StorageBlobLogs
| where TimeGenerated > ago(24h) and AuthenticationType == "Anonymous"
| summarize reads=count(), ips=dcount(CallerIpAddress) by AccountName, ObjectKey=tostring(split(Uri,"?")[0])
| order by reads desc

// AWS: activity by one access key
AWSCloudTrail
| where TimeGenerated > ago(30d) and UserIdentityAccessKeyId == "<AKIA...>"
| summarize calls=count(), firstSeen=min(TimeGenerated), lastSeen=max(TimeGenerated) by EventName, SourceIpAddress, AWSRegion
| order by calls desc

// AWS: logging tampering (ATT&CK T1562.008)
AWSCloudTrail
| where EventName in ("StopLogging","DeleteTrail","UpdateTrail","PutEventSelectors","DeleteFlowLogs","DisableSecurityHub","DeleteDetector")
| project TimeGenerated, EventName, UserIdentityArn, SourceIpAddress, AWSRegion

// Entra: new credentials added to apps or service principals (ATT&CK T1098.001)
AuditLogs
| where OperationName has_any ("Add service principal credentials","Certificates and secrets management")
| project TimeGenerated, OperationName, InitiatedBy=tostring(InitiatedBy.user.userPrincipalName), Target=tostring(TargetResources[0].displayName)
```

## 8. Containment one-liners (dry-run first)
```bash
# Azure storage: check, then block public blob access
az storage account show -n <account> -g <rg> --query "{publicBlob:allowBlobPublicAccess,net:publicNetworkAccess}"
# ⚠️ changes access for all anonymous clients of this account
az storage account update -n <account> -g <rg> --allow-blob-public-access false

# AWS S3: check, then block public access on the bucket
aws s3api get-public-access-block --bucket <bucket>
# ⚠️ breaks any intended public use (static sites, public datasets)
aws s3api put-public-access-block --bucket <bucket> --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

# AWS key: deactivate (reversible) before delete (not reversible)
aws iam list-access-keys --user-name <user>
# ⚠️
aws iam update-access-key --user-name <user> --access-key-id <AKIA...> --status Inactive

# Azure app secret: list, then remove the leaked one
az ad app credential list --id <app-id> -o table
# ⚠️
az ad app credential delete --id <app-id> --key-id <key-id>
```
```powershell
# ⚠️ Entra: disable user and revoke refresh tokens
Update-MgUser -UserId <upn> -AccountEnabled:$false
Revoke-MgUserSignInSession -UserId <upn>
```

## 9. Decisions
Numbers in this table are a suggested default, tune to your environment.

| Situation | Default decision |
|---|---|
| Finding on a resource with no owner tag | Assign to subscription/account owner, add a tag-required policy to stop recurrence |
| Team asks for public bucket / container | Front with CloudFront OAC or Front Door + private origin; exception only for genuine public data sets |
| Policy in audit for > 90 days with < 5 violations | Move to deny with 2 weeks notice |
| Need a cloud key for a SaaS integration | Prefer OIDC / federated credential; if impossible, key in vault, 90 day rotation, IP condition, alert on use from new IP |
| Request for Owner on a subscription | Contributor + scoped role assignment rights via PIM; Owner only via PIM with approval |
| Key rotation vs re-encryption | Rotation of KMS / Key Vault key versions does not re-encrypt existing data; plan re-encryption only if old version is compromised |
