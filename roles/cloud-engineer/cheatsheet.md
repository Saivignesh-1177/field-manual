# Cloud Engineer: cheatsheet

Purpose: the az, aws, gcloud, PowerShell (Microsoft.Graph) and terraform lines a cloud engineer reaches for most, grouped by task.

Use when: you need the exact command now. Replace every `<placeholder>`. Read-only unless marked ⚠️.

---

## 0. Know where you are (run first, every time)

```bash
az account show --query "{sub:name, id:id, tenant:tenantId}" -o table   # which subscription the next az call hits
aws sts get-caller-identity                                              # which account/role the next aws call hits
gcloud config list --format="value(core.account,core.project)"           # which identity/project gcloud uses
```

```powershell
Get-MgContext | Select-Object Account, TenantId, Scopes                  # Graph session identity and granted scopes
```

## 1. Inventory

```bash
# Azure: every subscription you can see
az account list --query "[].{name:name,id:id,state:state}" -o table
# Azure Resource Graph: all public IPs across subscriptions (needs resource-graph extension, auto-installs on first use)
az graph query -q "Resources | where type =~ 'microsoft.network/publicipaddresses' | project name, resourceGroup, subscriptionId, ip=properties.ipAddress" --first 1000 -o table
# AWS: every account in the org
aws organizations list-accounts --query 'Accounts[].[Id,Name,Status]' --output table
# GCP: every project under the org
gcloud projects list --filter="parent.id=<org-id>" --format="table(projectId,name,lifecycleState)"
# GCP: every bucket in an org via Cloud Asset Inventory
gcloud asset search-all-resources --scope=organizations/<org-id> --asset-types=storage.googleapis.com/Bucket --format="table(name,location)"
```

## 2. Identity and privileged access

```bash
# Azure: who holds Owner on a subscription (direct assignments)
az role assignment list --scope /subscriptions/<subscription-id> --role Owner --query "[].{who:principalName,type:principalType}" -o table
# Azure: service principals with client secrets (check endDateTime for expiry)
az ad app credential list --id <app-id> --query "[].{name:displayName,end:endDateTime}" -o table
# AWS: credential report (MFA, key age, last use) for every IAM user
aws iam generate-credential-report && aws iam get-credential-report --query Content --output text | base64 -d > cred-report.csv
# AWS: root account MFA and access keys present? (CIS AWS 1.4, 1.5)
aws iam get-account-summary --query 'SummaryMap.[AccountMFAEnabled,AccountAccessKeysPresent]'
# GCP: who holds roles/owner on a project
gcloud projects get-iam-policy <project-id> --flatten="bindings[].members" --filter="bindings.role:roles/owner" --format="table(bindings.members)"
# GCP: user-managed service account keys (should be zero)
gcloud iam service-accounts keys list --iam-account=<sa-email> --managed-by=user
```

```powershell
# Entra: Global Administrator members (Microsoft.Graph module)
Connect-MgGraph -Scopes "RoleManagement.Read.Directory","Directory.Read.All"
$ga = Get-MgDirectoryRole -Filter "displayName eq 'Global Administrator'"
Get-MgDirectoryRoleMember -DirectoryRoleId $ga.Id | ForEach-Object { $_.AdditionalProperties.userPrincipalName }

# Entra: app registrations with secrets expiring in the next 30 days
Get-MgApplication -All -Property DisplayName,AppId,PasswordCredentials |
  ForEach-Object { $app = $_; $_.PasswordCredentials | Where-Object { $_.EndDateTime -lt (Get-Date).AddDays(30) } |
  Select-Object @{n='App';e={$app.DisplayName}}, @{n='AppId';e={$app.AppId}}, EndDateTime }

# Entra: Conditional Access policies and their state
Get-MgIdentityConditionalAccessPolicy | Select-Object DisplayName, State
```

## 3. Network exposure

```bash
# AWS: security groups allowing 0.0.0.0/0 on port 22 (CIS AWS 5.2)
aws ec2 describe-security-groups --filters Name=ip-permission.cidr,Values=0.0.0.0/0 Name=ip-permission.from-port,Values=22 --query 'SecurityGroups[].[GroupId,GroupName,VpcId]' --output table
# AWS: instances still allowing IMDSv1 (CIS AWS 5.6)
aws ec2 describe-instances --filters Name=metadata-options.http-tokens,Values=optional --query 'Reservations[].Instances[].InstanceId' --output text
# AWS: VPCs without flow logs: list flow logs, compare against describe-vpcs
aws ec2 describe-flow-logs --query 'FlowLogs[].[ResourceId,LogDestinationType,FlowLogStatus]' --output table
# Azure: NSG rules open to Internet on 3389/22 via Resource Graph
az graph query -q "Resources | where type =~ 'microsoft.network/networksecuritygroups' | mv-expand r=properties.securityRules | where r.properties.access == 'Allow' and r.properties.direction == 'Inbound' and tostring(r.properties.sourceAddressPrefix) in ('*','Internet','0.0.0.0/0') | project name, resourceGroup, rule=r.name, port=r.properties.destinationPortRange" -o table
# Azure: effective NSG and routes on a NIC (what actually applies)
az network nic list-effective-nsg -g <rg> -n <nic-name>
az network nic show-effective-route-table -g <rg> -n <nic-name> -o table
# Azure: will this packet be allowed? (Network Watcher IP flow verify)
az network watcher test-ip-flow -g <rg> --vm <vm-name> --direction Inbound --protocol TCP --local <vm-private-ip>:443 --remote <source-ip>:50000
# GCP: firewall rules open to the world
gcloud compute firewall-rules list --filter="sourceRanges:0.0.0.0/0 AND direction=INGRESS" --format="table(name,network,allowed[].map().firewall_rule().list())"
```

## 4. Data exposure and encryption

```bash
# AWS: account-level S3 Block Public Access (all four should be true)
aws s3control get-public-access-block --account-id <account-id>
# Azure: storage accounts that allow blob public access or shared key
az storage account list --query "[?allowBlobPublicAccess==\`true\` || allowSharedKeyAccess==\`true\`].{name:name,rg:resourceGroup}" -o table
# Azure: Key Vaults with public network access enabled
az keyvault list --query "[].name" -o tsv | xargs -I{} az keyvault show -n {} --query "{name:name,public:properties.publicNetworkAccess,purge:properties.enablePurgeProtection}" -o tsv
# GCP: bucket public access prevention setting
gcloud storage buckets describe gs://<bucket> --format="value(public_access_prevention)"
```

## 5. Audit logging

```bash
aws cloudtrail describe-trails --query 'trailList[].[Name,IsMultiRegionTrail,IsOrganizationTrail,LogFileValidationEnabled]' --output table  # org trail, all regions, validation on
aws cloudtrail get-trail-status --name <trail-name> --query '[IsLogging,LatestDeliveryTime]'                                                   # still delivering?
aws guardduty list-detectors                                                                                                                # GuardDuty on in this region?
az monitor diagnostic-settings subscription list --subscription <subscription-id> -o table                                                  # Activity Log exported?
az monitor activity-log list -g <rg> --offset 1d --query "[?authorization.action!=null].{when:eventTimestamp,who:caller,op:operationName.value}" -o table  # who changed what in 24h
gcloud logging read 'protoPayload.methodName="SetIamPolicy"' --freshness=1d --limit=20 --format=json                                         # IAM changes in 24h
```

## 6. Compute triage

```bash
# Azure
az vm get-instance-view -g <rg> -n <vm> --query "instanceView.statuses[].displayStatus" -o tsv
az vm boot-diagnostics get-boot-log -g <rg> -n <vm> | tail -50
az vm run-command invoke -g <rg> -n <vm> --command-id RunShellScript --scripts "systemctl --failed; df -h"
# AWS
aws ec2 describe-instance-status --instance-ids <instance-id> --include-all-instances
aws ec2 get-console-output --instance-id <instance-id> --latest --output text | tail -50
aws ssm start-session --target <instance-id>
# GCP
gcloud compute instances describe <vm> --zone <zone> --format="value(status)"
gcloud compute instances get-serial-port-output <vm> --zone <zone> | tail -50
gcloud compute ssh <vm> --zone <zone> --tunnel-through-iap
```

## 7. Quotas and limits

```bash
az vm list-usage --location <region> -o json | jq -r '.[] | select((.limit|tonumber) > 0 and (.currentValue|tonumber) >= (.limit|tonumber) * 0.8) | [.localName, .currentValue, .limit] | @tsv'   # >=80% used (JMESPath has no arithmetic, so filter in jq)
az network list-usages --location <region> -o table
aws service-quotas get-service-quota --service-code ec2 --quota-code L-1216C47A --query 'Quota.Value'   # Running On-Demand Standard vCPUs
aws service-quotas list-requested-service-quota-change-history --service-code ec2 --output table
gcloud compute regions describe <region> --flatten=quotas --format="table(quotas.metric,quotas.usage,quotas.limit)"
```

## 8. Backup and restore

```bash
az backup job list -g <rg> -v <vault> --status Failed -o table
aws backup list-backup-jobs --by-state FAILED --by-created-after <yyyy-mm-dd> --query 'BackupJobs[].[ResourceArn,StatusMessage]' --output table
aws backup list-recovery-points-by-backup-vault --backup-vault-name <vault> --query 'RecoveryPoints[0:5].[RecoveryPointArn,CreationDate,Status]' --output table
gcloud sql backups list --instance=<sql-instance> --limit=5
```

## 9. Certificates

```bash
aws acm list-certificates --certificate-statuses ISSUED --query 'CertificateSummaryList[].[DomainName,NotAfter]' --output table
az keyvault certificate list --vault-name <kv> --query "[].{name:name,expires:attributes.expires}" -o table
gcloud compute ssl-certificates list --format="table(name,type,expireTime)"
echo | openssl s_client -connect <host>:443 -servername <host> 2>/dev/null | openssl x509 -noout -enddate -issuer   # what the endpoint actually serves
```

## 10. Cost and tags

```bash
aws ce get-cost-and-usage --time-period Start=<yyyy-mm-01>,End=<yyyy-mm-01> --granularity MONTHLY --metrics UnblendedCost --group-by Type=TAG,Key=cost-centre
az graph query -q "Resources | where isnull(tags['owner']) or isnull(tags['cost-centre']) | summarize count() by type | order by count_ desc" -o table   # untagged by type
```

## 11. Terraform (infra changes)

```bash
terraform fmt -check -recursive && terraform validate          # cheap checks before plan
terraform plan -out=tfplan                                      # always plan to a file
terraform show -json tfplan | jq '[.resource_changes[] | select(.change.actions | index("delete"))] | length'   # count of deletes before you apply
terraform plan -refresh-only -detailed-exitcode                 # drift check: exit 2 = drift
terraform apply tfplan                                          # ⚠️ applies exactly what was planned
```

## 12. Decisions

| Situation | Do | Do not |
|---|---|---|
| Team wants SSH from home | Bastion / SSM / IAP | Add their home IP to an NSG/SG |
| App needs storage key | Managed identity + RBAC on the account | Put the key in app settings |
| New region requested | Check guardrails, IP plan, log routing for that region first | Allow the region and fix later |
| Finding says "public bucket" | Confirm data class, block, then ask | Wait for owner reply before blocking a confidential bucket |
| Pipeline needs prod deploy | OIDC role scoped to that account and repo/branch | Long-lived access key in CI variables |
