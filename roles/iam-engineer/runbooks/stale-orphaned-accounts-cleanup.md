# Runbook: stale and orphaned accounts cleanup

Purpose: find enabled identities that are unused or ownerless across Entra ID, Okta, AWS, and Azure, then disable and delete them safely in stages.
Use when: monthly hygiene sweep, before an audit, after a reorg or acquisition, or when the stale-account metric breaches target.

Owner: IAM engineering. Anchors: NIST SP 800-53 AC-2(3), AC-2(2), IA-4; ISO/IEC 27001:2022 A.5.18; SOC 2 CC6.2; PCI DSS 4.0.1 8.2.6 (inactive user accounts removed or disabled within 90 days), 8.6.1; CIS Controls v8 5.3 (CIS sets 45 days of inactivity; adopt that if you report against CIS).

---

## Definitions

Thresholds below (except the PCI DSS 8.2.6 90-day maximum for in-scope user accounts), the 7-day notice, the 30-day delete wait and the 2% target are suggested defaults, tune to your environment.

| Term | Rule |
|---|---|
| Stale human | Enabled member, no interactive or non-interactive sign-in for 90 days, created more than 90 days ago |
| Stale guest | Enabled guest, no sign-in for 60 days, or invite never redeemed after 30 days |
| Orphaned human | Enabled account with no matching active HR or contractor record |
| Stale non-human | Service principal, managed identity, IAM role, IAM user key unused for 90 days |
| Orphaned non-human | No owner team in the [service identity register](../templates/service-identity-standard.md) and no owner set on the object |

Exempt: break-glass accounts, accounts on approved leave (HR flag), accounts with an active [exception](../../../shared/security-exception.md).

## Trigger
- First business day of each month (scheduled), or on demand.

## Preconditions
- Read roles: Entra Global Reader + Reports Reader; Okta read-only admin; AWS `SecurityAudit` in each account; HR active-worker export for the same date.
- Change ticket open for the disable wave ([change request](../../../shared/change-request.md)), standard change type.
- Leave/sabbatical list from HR.

## Steps

### 1. Collect (read-only)
Entra humans and guests:
```powershell
Connect-MgGraph -Scopes "User.Read.All","AuditLog.Read.All","Application.Read.All","Directory.Read.All"
$cut = (Get-Date).ToUniversalTime().AddDays(-90)
$users = Get-MgUser -All -Filter "accountEnabled eq true" -Property "id,userPrincipalName,userType,employeeId,createdDateTime,externalUserState,signInActivity"
$users | Where-Object {
    $last = @($_.SignInActivity.LastSignInDateTime, $_.SignInActivity.LastNonInteractiveSignInDateTime) | Where-Object { $_ } | Sort-Object -Descending | Select-Object -First 1
    ($null -eq $last -or $last -lt $cut) -and $_.CreatedDateTime -lt $cut
} | Select-Object Id, UserPrincipalName, UserType, EmployeeId, ExternalUserState,
    @{n='LastInteractive';e={$_.SignInActivity.LastSignInDateTime}},
    @{n='LastNonInteractive';e={$_.SignInActivity.LastNonInteractiveSignInDateTime}} |
  Export-Csv "stale-entra-$(Get-Date -Format yyyyMM).csv" -NoTypeInformation
```
Entra apps with no owner:
```powershell
Get-MgApplication -All -Property "id,appId,displayName,createdDateTime" | ForEach-Object {
  if (-not (Get-MgApplicationOwner -ApplicationId $_.Id)) { [pscustomobject]@{App=$_.DisplayName; AppId=$_.AppId; Created=$_.CreatedDateTime} }
} | Export-Csv "orphan-apps-$(Get-Date -Format yyyyMM).csv" -NoTypeInformation
```
Service principal last sign-in (beta API, global cloud only; needs AuditLog.Read.All and, delegated, Reports Reader, Security Reader or Security Administrator; follow `@odata.nextLink` for more pages):
```powershell
Connect-MgGraph -Scopes "AuditLog.Read.All"
Invoke-MgGraphRequest -Method GET -Uri "https://graph.microsoft.com/beta/reports/servicePrincipalSignInActivities" -OutputType PSObject |
  Select-Object -ExpandProperty value | Select-Object appId, @{n='LastSignIn';e={$_.lastSignInActivity.lastSignInDateTime}}
# Same data with the beta module: Get-MgBetaReportServicePrincipalSignInActivity -All
```
Okta:
```bash
# GNU date (Linux). On macOS/BSD replace the date call with: date -u -v-90d +%Y-%m-%dT%H:%M:%S.000Z
curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users?filter=status%20eq%20%22ACTIVE%22&limit=200" \
 | jq -r --arg cut "$(date -u -d '-90 days' +%Y-%m-%dT%H:%M:%S.000Z)" '.[] | select((.lastLogin // "1970-01-01T00:00:00.000Z") < $cut and .created < $cut) | [.id, .profile.login, (.lastLogin // "never")] | @tsv' > stale-okta.tsv
# Follow the Link: rel="next" header for more than 200 users
```
AWS (run per account, or loop over accounts with an org-wide read role):
```bash
aws iam generate-credential-report >/dev/null; sleep 10
aws iam get-credential-report --query Content --output text | base64 -d > cred-<account-id>.csv
# Columns: 1 user, 5 password_last_used, 9 key1_active, 11 key1_last_used, 14 key2_active, 16 key2_last_used
aws accessanalyzer list-findings-v2 --analyzer-arn <unused-access-analyzer-arn> --filter '{"findingType":{"eq":["UnusedIAMRole"]},"status":{"eq":["ACTIVE"]}}'
aws accessanalyzer list-findings-v2 --analyzer-arn <unused-access-analyzer-arn> --filter '{"findingType":{"eq":["UnusedIAMUserAccessKey"]},"status":{"eq":["ACTIVE"]}}'
```
Azure RBAC assignments to deleted principals (shows as "Unknown" type):
```bash
az role assignment list --all --query "[?principalType=='Unknown' || principalName==''].{id:id,scope:scope,role:roleDefinitionName}" -o table
```

### 2. Match and classify
1. Join human lists to the HR active export on `employeeId`. No HR match = orphaned (higher priority than stale).
2. Remove exempt accounts (break-glass, leave list, exceptions).
3. For each row assign: Disable / Owner confirm / Keep (with reason).
4. Non-human: look up owner in register; if none, check `createdBy` in audit logs and the last caller in CloudTrail or sign-in logs to find a team.

### 3. Notify (non-human and ambiguous humans)
- Message owner team (or manager for humans): "will be disabled on <date + 7 days> unless you reply with reason." Record in ticket.

### 4. Disable wave ⚠️ (day 7)
Dry run first: print what will change.
```powershell
$targets = Import-Csv .\disable-wave-<yyyymm>.csv   # columns: Id, UserPrincipalName
$targets | ForEach-Object { "WOULD DISABLE: $($_.UserPrincipalName)" }
```
Then apply:
```powershell
$targets | ForEach-Object {
  Update-MgUser -UserId $_.Id -AccountEnabled:$false
  Update-MgUser -UserId $_.Id -OnPremisesExtensionAttributes @{ extensionAttribute10 = "stale-disabled-$(Get-Date -Format yyyyMMdd)" }
}
```
Note: the extension attribute tag only works for cloud-only users (Graph rejects onPremisesExtensionAttributes writes for synced users); for synced users disable and tag in AD. The two calls can be combined: `Update-MgUser -UserId $_.Id -AccountEnabled:$false -OnPremisesExtensionAttributes @{ extensionAttribute10 = "..." }`.
```bash
curl -s -X POST -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/lifecycle/suspend"
aws iam update-access-key --user-name <name> --access-key-id <key-id> --status Inactive
aws iam delete-login-profile --user-name <name>          # removes console password; cannot be undone, only recreated
```
Service principals: disable sign-in rather than delete:
```powershell
Update-MgServicePrincipal -ServicePrincipalId <sp-id> -AccountEnabled:$false
```
AWS roles: attach a deny rather than delete:
```bash
aws iam put-role-policy --role-name <role> --policy-name StaleQuarantine --policy-document '{"Version":"2012-10-17","Statement":[{"Effect":"Deny","Action":"*","Resource":"*"}]}'
```

### 5. Delete wave ⚠️ (day 30 after disable, nobody complained)
```powershell
Remove-MgUser -UserId <id>                 # soft-deleted, restorable for 30 days
Remove-MgApplication -ApplicationId <app-object-id>   # soft-deleted, restorable for 30 days
```
```bash
curl -s -X POST -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/lifecycle/deactivate"
aws iam delete-access-key --user-name <name> --access-key-id <key-id>
```
AWS IAM user and role deletion needs all attached policies, keys, MFA devices, group memberships removed first; delete through IaC where the resource is managed, otherwise detach then `aws iam delete-user` / `aws iam delete-role`.
Azure orphaned assignments: `az role assignment delete --ids <assignment-id>`.

## Verification
- [ ] Stale ratio after the wave below 2% (README metric 5).
- [ ] Re-run step 1: disabled items no longer appear as enabled.
- [ ] No business outage tickets traced to the wave within 7 days (if any, record in lessons).
- [ ] Register and catalogue updated for removed non-human identities.

## Rollback
- Entra user disabled: `Update-MgUser -UserId <id> -AccountEnabled:$true`.
- Entra user or app deleted (within 30 days): `Restore-MgDirectoryDeletedItem -DirectoryObjectId <id>`.
- Okta suspended: `POST /api/v1/users/<id>/lifecycle/unsuspend`. Okta deactivated: `POST /api/v1/users/<id>/lifecycle/activate?sendEmail=false` (app assignments may need re-provisioning).
- AWS key inactive: `aws iam update-access-key --status Active`. Deleted key: cannot restore; issue a new one or, better, move the workload to a role.
- AWS role quarantine: `aws iam delete-role-policy --role-name <role> --policy-name StaleQuarantine`.

## Evidence to keep
- Raw exports from step 1 with date.
- Classified list with decisions and who confirmed.
- Notification records.
- Disable and delete logs (audit log entries).
- Metric before and after. Auditors for PCI DSS 8.2.6 and AC-2(3) will sample from these.
