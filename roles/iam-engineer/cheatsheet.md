# IAM Engineer: cheatsheet

Purpose: the identity commands and checks used most, copy-paste ready, one line of "why" each.
Use when: you need to look up, contain, or report on an identity right now.

Conventions: `<upn>` user principal name, `<user-id>` object ID, `<tenant>` tenant ID or domain, `$OKTA` = `https://<org>.okta.com`, `$OKTA_TOKEN` = API token (prefer an OAuth service app with scoped grants for automation; SSWS tokens inherit the creating admin's rights). ⚠️ = changes state; run the read form first.

---

## Connect

```powershell
# Graph: request only the scopes you need for this task
Connect-MgGraph -TenantId <tenant> -Scopes "User.Read.All","AuditLog.Read.All","Directory.Read.All"
Get-MgContext   # why: confirm tenant and scopes before running anything that writes
```
```bash
az login --tenant <tenant> && az account show -o table        # why: confirm tenant
aws sts get-caller-identity                                    # why: confirm account and role before IAM changes
curl -s -H "Authorization: SSWS $OKTA_TOKEN" -H "Accept: application/json" "$OKTA/api/v1/users/me" | jq '.profile.login'   # why: confirm token works and whose it is
```

## Look up an identity

```powershell
Get-MgUser -UserId <upn> -Property "id,displayName,accountEnabled,userType,createdDateTime,onPremisesSyncEnabled,signInActivity" | Format-List   # why: enabled? synced from AD? last sign-in
Get-MgUserMemberOf -UserId <user-id> -All | ForEach-Object { $_.AdditionalProperties.displayName }   # why: groups and directory roles
Get-MgUserAuthenticationMethod -UserId <user-id> | Select-Object Id, @{n='Type';e={$_.AdditionalProperties.'@odata.type'}}   # why: spot attacker-added MFA methods
Get-MgRoleManagementDirectoryRoleAssignment -Filter "principalId eq '<user-id>'" -All   # why: active directory role assignments
Get-MgRoleManagementDirectoryRoleEligibilitySchedule -Filter "principalId eq '<user-id>'" -All   # why: PIM-eligible roles
```
```bash
az role assignment list --assignee <user-id> --all -o table                      # why: Azure RBAC across all scopes you can see
aws iam list-attached-user-policies --user-name <name>                           # why: managed policies on an IAM user
aws iam list-groups-for-user --user-name <name>                                  # why: inherited group policies
aws iam list-access-keys --user-name <name>                                      # why: key IDs and status
aws iam get-access-key-last-used --access-key-id <key-id>                        # why: is the key in use, from which service/region
curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<login>" | jq '{id,status,lastLogin,profile:.profile.login}'   # why: status and last login
curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/factors" | jq '.[] | {id,factorType,provider,status,created}'   # why: enrolled factors
curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/roles" | jq '.[].type'   # why: admin roles
```

## Contain (compromised account): order matters

| Step | Entra / M365 | Okta | AWS |
|---|---|---|---|
| 1. Block sign-in ⚠️ | `Update-MgUser -UserId <user-id> -AccountEnabled:$false` | `curl -X POST ... /api/v1/users/<id>/lifecycle/suspend` | `aws iam attach-user-policy --user-name <name> --policy-arn arn:aws:iam::aws:policy/AWSDenyAll` |
| 2. Kill sessions ⚠️ | `Revoke-MgUserSignInSession -UserId <user-id>` | `curl -X DELETE ".../api/v1/users/<id>/sessions?oauthTokens=true"` | Revoke role sessions with `aws:TokenIssueTime` deny (see runbook) |
| 3. Kill keys ⚠️ | remove app secrets / attacker MFA methods | reset factors | `aws iam update-access-key --user-name <name> --access-key-id <key-id> --status Inactive` |
| 4. Reset credential ⚠️ | password reset + TAP for re-registration | `lifecycle/expire_password` after unsuspend | `aws iam delete-login-profile` only if console use not needed |

Why this order: disable first so a refresh during revocation cannot mint new tokens. Full procedure: [runbooks/compromised-account.md](runbooks/compromised-account.md).

## Sign-in and audit investigation

```powershell
Get-MgAuditLogSignIn -Filter "userPrincipalName eq '<upn>' and createdDateTime ge 2026-12-01T00:00:00Z" -Top 200 |
  Select-Object CreatedDateTime, IPAddress, AppDisplayName, ClientAppUsed, @{n='Country';e={$_.Location.CountryOrRegion}}, @{n='Err';e={$_.Status.ErrorCode}}, RiskLevelDuringSignIn   # why: where, what app, success or not
Get-MgAuditLogDirectoryAudit -Filter "initiatedBy/user/userPrincipalName eq '<upn>'" -Top 100 | Select-Object ActivityDateTime, ActivityDisplayName, Result   # why: what the identity changed
Get-MgRiskyUser -Filter "riskState eq 'atRisk'" | Select-Object UserPrincipalName, RiskLevel, RiskLastUpdatedDateTime   # why: daily risky-user queue
Get-MgOauth2PermissionGrant -Filter "principalId eq '<user-id>'" | Select-Object ClientId, Scope   # why: apps the user consented to (illicit consent)
Get-MgUserMailFolderMessageRule -UserId <user-id> -MailFolderId inbox | Select-Object DisplayName, IsEnabled, Actions   # why: forwarding/delete rules after BEC
```
```kusto
// Sentinel: sign-ins from more than 3 countries for one user in 24 h
SigninLogs
| where TimeGenerated > ago(1d) and ResultType == "0"
| summarize Countries = make_set(LocationDetails.countryOrRegion), N = dcount(tostring(LocationDetails.countryOrRegion)) by UserPrincipalName
| where N > 3
```
```kusto
// Sentinel: directory role assignments not made by the PIM service (PIM activations are initiated by the MS-PIM app)
AuditLogs
| where TimeGenerated > ago(7d)
| where OperationName == "Add member to role"
| where tostring(InitiatedBy.app.displayName) != "MS-PIM"
| extend Actor = tostring(InitiatedBy.user.userPrincipalName), Target = tostring(TargetResources[0].userPrincipalName)
| mv-apply p = TargetResources[0].modifiedProperties on (where tostring(p.displayName) == "Role.DisplayName" | project Role = trim(@'"', tostring(p.newValue)))
| project TimeGenerated, Actor, Target, Role
```
```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=Username,AttributeValue=<name> --start-time 2026-12-01T00:00:00Z --max-results 50 --query 'Events[].[EventTime,EventName,EventSource]' -o table   # why: last 90 days of management events by that user
curl -s -G -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/logs" --data-urlencode 'filter=actor.alternateId eq "<login>"' --data-urlencode 'since=2026-12-01T00:00:00Z' | jq '.[] | {published,eventType,outcome:.outcome.result,ip:.client.ipAddress}'   # why: Okta system log for one user
```

## Hygiene reports

```powershell
# Stale members: enabled, no sign-in in 90 days (needs AuditLog.Read.All)
$cut = (Get-Date).AddDays(-90)
Get-MgUser -All -Filter "accountEnabled eq true" -Property "id,userPrincipalName,userType,createdDateTime,signInActivity" |
  Where-Object { $_.SignInActivity.LastSignInDateTime -lt $cut -and $_.CreatedDateTime -lt $cut } |
  Select-Object UserPrincipalName, UserType, @{n='LastSignIn';e={$_.SignInActivity.LastSignInDateTime}}   # why: AC-2(3), PCI 8.2.6 inactive accounts

Get-MgReportAuthenticationMethodUserRegistrationDetail -All |
  Where-Object { -not $_.IsMfaRegistered } | Select-Object UserPrincipalName, IsAdmin   # why: MFA coverage gaps, admins first

Get-MgApplication -All -Property "id,appId,displayName,passwordCredentials,keyCredentials" |
  ForEach-Object { $a=$_; $a.PasswordCredentials | ForEach-Object { [pscustomobject]@{App=$a.DisplayName; AppId=$a.AppId; Type='secret'; Ends=$_.EndDateTime} } } |
  Sort-Object Ends   # why: client secrets inventory and expiry

Get-MgIdentityConditionalAccessPolicy -All | Select-Object DisplayName, State, ModifiedDateTime   # why: quick CA state check
Get-MgIdentityConditionalAccessPolicy -All | ConvertTo-Json -Depth 10 | Out-File ca-export.json   # why: baseline for diff in repo
```
```bash
aws iam generate-credential-report && sleep 10 && aws iam get-credential-report --query Content --output text | base64 -d > cred-report.csv   # why: every IAM user, password/key age and last use
aws iam list-roles --query 'Roles[].RoleName' --output text | tr '\t' '\n' | while read r; do aws iam get-role --role-name "$r" --query 'Role.[RoleName,RoleLastUsed.LastUsedDate]' --output text; done   # why: unused roles
aws accessanalyzer list-findings-v2 --analyzer-arn <unused-access-analyzer-arn> --filter '{"status":{"eq":["ACTIVE"]}}'   # why: unused roles, keys, permissions (needs ACCOUNT_UNUSED_ACCESS analyzer; unused-access findings come from the v2 call)
az ad app credential list --id <app-id> -o table                       # why: secrets/certs on one app registration
az ad sp list --all --query "[?servicePrincipalType=='Application'].{name:displayName,appId:appId}" -o table   # why: service principal inventory
curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users?filter=status%20eq%20%22ACTIVE%22&limit=200" | jq -r '.[] | [.profile.login, (.lastLogin // "never")] | @tsv'   # why: Okta stale review (follow Link: rel="next" for paging)
```

## Privileged access

```powershell
# Global Administrator template ID is fixed across tenants
Get-MgRoleManagementDirectoryRoleAssignment -Filter "roleDefinitionId eq '62e90394-69f5-4237-9190-012177145e10'" -All -ExpandProperty principal |
  Select-Object PrincipalId, @{n='Name';e={$_.Principal.AdditionalProperties.userPrincipalName}}   # why: target is break-glass only as permanent
Get-MgRoleManagementDirectoryRoleAssignmentScheduleInstance -All | Where-Object AssignmentType -eq 'Activated'   # why: who is elevated right now
```
```bash
aws iam list-entities-for-policy --policy-arn arn:aws:iam::aws:policy/AdministratorAccess   # why: who holds full admin in this account
aws sso-admin list-instances                                                                  # why: Identity Center instance and store IDs
```

## Decisions

The 90-day key age and 14-day wait below are suggested defaults, tune to your environment.

| Situation | Do | Do not |
|---|---|---|
| User reports MFA prompt they did not start | Treat as password compromised: reset, revoke sessions, check sign-ins | Tell them to "just deny it" |
| Risky sign-in, user confirms it was them on a new laptop | Dismiss risk after confirming device; note in ticket | Dismiss without talking to the user |
| App owner wants a CA exclusion | Exception with expiry and compensating control | Add to a standing "excluded" group |
| Service account needs MFA exclusion | Move to workload identity (managed identity / federation); if impossible, CA to named location + exception | Exclude and forget |
| IAM user key older than 90 days, owner unknown | Check last used; deactivate (not delete), wait 14 days, then delete | Delete immediately |
| Request for permanent Global Admin | Eligible via PIM with approval | Permanent assignment |
