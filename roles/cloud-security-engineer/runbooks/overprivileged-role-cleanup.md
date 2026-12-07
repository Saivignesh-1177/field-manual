# Runbook: overprivileged role cleanup (Azure RBAC, Entra roles, AWS IAM)

Reduce standing and unused privileges to what each identity actually uses, without breaking production.
Use when: quarterly privilege sweep, CSPM / CIEM flags excessive permissions, an audit finding on AC-6, or after an incident showed a large blast radius.

ATT&CK mitigated: T1078.004 (Valid Accounts: Cloud Accounts), T1098.003 (Additional Cloud Roles). Controls: NIST AC-2(3), AC-6, AC-6(5), AC-6(7), AC-6(9); MCSB PA-1, PA-2, PA-7; FSBP IAM.1, IAM.21.

## Trigger
- Scheduled sweep (quarterly)
- Access Analyzer unused access findings, Defender CSPM / Entra Permissions Management style "overprovisioned identity" recommendations
- New Owner / AdministratorAccess / Global Administrator assignment outside PIM

## Preconditions
- Read access at root MG and delegated admin for IAM Access Analyzer
- At least 90 days of usage data (CloudTrail, activity log) for identities in scope; less means you are guessing
- Change window agreed with owners for production identities
- Rollback list prepared (step 3) before removing anything

## Steps

### 1. Build the list
Azure RBAC, privileged roles:
```bash
az role assignment list --all --include-inherited --query "[?contains(['Owner','User Access Administrator','Contributor','Role Based Access Control Administrator'], roleDefinitionName)].{principal:principalName,id:principalId,type:principalType,role:roleDefinitionName,scope:scope}" -o json > evidence/azure-priv-$(date -u +%Y%m%d).json
```
Entra roles (active vs eligible):
```powershell
Get-MgRoleManagementDirectoryRoleAssignment -All -ExpandProperty Principal | Select-Object PrincipalId, RoleDefinitionId, DirectoryScopeId | Export-Csv evidence/entra-active.csv -NoTypeInformation
Get-MgRoleManagementDirectoryRoleEligibilitySchedule -All | Select-Object PrincipalId, RoleDefinitionId | Export-Csv evidence/entra-eligible.csv -NoTypeInformation
```
AWS: unused access analyzer (create once per org, from the delegated admin account):
```bash
aws accessanalyzer create-analyzer --analyzer-name org-unused --type ORGANIZATION_UNUSED_ACCESS --configuration '{"unusedAccess":{"unusedAccessAge":90}}'
aws accessanalyzer list-findings-v2 --analyzer-arn <unused-analyzer-arn> --filter '{"status":{"eq":["ACTIVE"]}}' --query "findings[].[findingType,resource,resourceOwnerAccount]" --output table
```
Finding types to work: `UnusedIAMRole`, `UnusedIAMUserAccessKey`, `UnusedIAMUserPassword`, `UnusedPermission`.

### 2. Classify each identity
Day counts in this runbook are a suggested default, tune to your environment.

| Class | Rule | Action |
|---|---|---|
| Dead | No sign-in / no API use in 90 days | Disable, then delete after 30 days |
| Human, standing privileged | Active Owner / GA / admin policy | Convert to PIM eligible / Identity Center permission set with session limit |
| Workload, broad role | Contributor / AdministratorAccess on SP or role | Replace with custom role or scoped policy from observed use |
| Workload, right-sized | Uses most of what it has | Leave; record review |
| Break-glass | Documented emergency account | Leave; confirm alerting and quarterly test |

### 3. Derive least privilege from usage
AWS, per role:
```bash
aws iam generate-service-last-accessed-details --arn arn:aws:iam::<account-id>:role/<role> --granularity ACTION_LEVEL
aws iam get-service-last-accessed-details --job-id <job-id> --query "ServicesLastAccessed[?TotalAuthenticatedEntities>\`0\`].[ServiceNamespace,LastAuthenticated]" --output table
```
For an action-level draft policy, IAM Access Analyzer policy generation from CloudTrail is available in the console and via `aws accessanalyzer start-policy-generation`; treat its output as a draft and review resource ARNs by hand.

Azure, what the principal actually wrote:
```kql
AzureActivity
| where TimeGenerated > ago(90d) and Caller in ("<object-id>", "<upn-or-app-id>")
| where CategoryValue == "Administrative" and ActivityStatusValue =~ "Success"
| summarize count() by OperationNameValue, ResourceProviderValue
| order by count_ desc
```
Build a custom role from that list with `Actions` limited to the observed operations at the narrowest scope that works.

Save the current assignment / policy JSON for every identity you will touch:
```bash
az role assignment list --assignee <object-id> --all -o json > evidence/rollback-<object-id>.json
aws iam list-attached-role-policies --role-name <role> > evidence/rollback-<role>-attached.json
aws iam list-role-policies --role-name <role> > evidence/rollback-<role>-inline.json
```

### 4. Change, in this order
1. Add the new, narrower permission (custom role / scoped policy) next to the old one.
2. Wait one full business cycle (often 7 days; month-end jobs need a month) and watch for `AccessDenied` / `AuthorizationFailed`.
3. Remove the broad permission.

```bash
# dry run: confirm exactly which assignment will go
az role assignment list --assignee <object-id> --role Contributor --scope <scope> -o table
# ⚠️
az role assignment delete --assignee <object-id> --role Contributor --scope <scope>

# AWS dry run
aws iam list-attached-role-policies --role-name <role>
# ⚠️
aws iam detach-role-policy --role-name <role> --policy-arn arn:aws:iam::aws:policy/AdministratorAccess
```
Dead identities, AWS: deactivate keys and delete login profile before deleting the user. Azure SP: disable first (`Update-MgServicePrincipal -AccountEnabled:$false`), delete after 30 quiet days.

Humans: convert to PIM eligible with approval for Owner / UAA and Global Administrator; remove the active assignment after the eligible one is tested by the user.

### 5. Watch for breakage
```kql
AzureActivity
| where TimeGenerated > ago(1d) and ActivityStatusValue =~ "Failed" and Properties has "AuthorizationFailed"
| summarize count() by Caller, OperationNameValue

AWSCloudTrail
| where TimeGenerated > ago(1d) and ErrorCode in ("AccessDenied","Client.UnauthorizedOperation","UnauthorizedOperation")
| summarize count() by UserIdentityArn, EventName
```

## Verification
- Re-run step 1; privileged counts dropped as planned
- Access Analyzer unused findings for the cleaned roles move to resolved
- Standing privilege ratio metric updated in the [handbook metrics](../README.md#metrics)
- No open incident tickets from owners caused by the change after 14 days

## Rollback
Re-create from the saved JSON:
```bash
az role assignment create --assignee-object-id <object-id> --assignee-principal-type <User|ServicePrincipal|Group> --role "<role>" --scope <scope>
aws iam attach-role-policy --role-name <role> --policy-arn <policy-arn>
```
Rollback is a temporary state: open a ticket to find the missing permission and add it to the narrow role.

## Evidence to keep
- Before / after exports with dates
- Usage analysis used to justify each removal
- Owner approval per production identity
- Breakage watch results and any rollbacks
