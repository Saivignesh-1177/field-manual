# Runbook: user offboarding (security steps)

Remove a leaver's access completely and on time, keep the data the business needs, and prove it afterwards.

Use when: HR records a leaver (voluntary, involuntary, contract end), or a weekly reconciliation finds an enabled account for someone who has left. The IAM [joiner/mover/leaver process](../../iam-engineer/templates/joiner-mover-leaver-process.md) defines the automated flow; this runbook is the security analyst's checklist and the manual fallback.

| Field | Value |
|---|---|
| Owner | Information Security Analyst (security checks), IT / IAM (execution) |
| SLA | Voluntary: disabled within 4 h after last working time. Involuntary or high-risk: disabled during the exit meeting, within 1 h. (Suggested defaults, tune to your environment, as are the 5-day device return and 30 to 90 day retention windows below. PCI DSS 8.2.5 requires immediate revocation for terminated users in scope.) |
| Controls | NIST SP 800-53 PS-4, PS-5, AC-2, AC-2(3); ISO/IEC 27001:2022 A.5.11, A.5.18, A.6.5; SOC 2 TSC CC6.2, CC6.3; PCI DSS 4.0.1 8.2.5; HIPAA 45 CFR 164.308(a)(3)(ii)(C) |

## Trigger

- HR system leaver event, manager request, or reconciliation mismatch.

## Preconditions

- [ ] Leaver confirmed by HR record (never act on a chat message alone: offboarding requests are a social engineering route).
- [ ] Risk level set: **standard** (voluntary, no concerns) or **high** (involuntary, privileged access, notice of dispute, or move to a competitor).
- [ ] Manager named for data handover.
- [ ] Legal hold check done with Legal (affects mailbox and device retention).

## Steps

### A. Before the last day (high-risk leavers: before the meeting)

1. **List access** so nothing is missed:
   ```powershell
   Connect-MgGraph -Scopes "User.Read.All","Directory.Read.All","AuditLog.Read.All"
   $u = Get-MgUser -UserId <user@contoso.example> -Property Id,DisplayName,AccountEnabled,SignInActivity
   Get-MgUserMemberOf -UserId $u.Id -All | Select-Object @{n='Name';e={$_.AdditionalProperties.displayName}}, @{n='Type';e={$_.AdditionalProperties.'@odata.type'}}
   Get-MgUserAppRoleAssignment -UserId $u.Id -All | Select-Object ResourceDisplayName, AppRoleId
   Get-MgUserOwnedObject -UserId $u.Id -All | Select-Object Id, @{n='Type';e={$_.AdditionalProperties.'@odata.type'}}, @{n='Name';e={$_.AdditionalProperties.displayName}}
   Get-MgDeviceManagementManagedDevice -Filter "userPrincipalName eq '<user@contoso.example>'" | Select-Object DeviceName, SerialNumber
   ```
   Also check: apps outside SSO (from the SaaS inventory), cloud IAM users and access keys, VPN or bastion accounts, code hosting org membership, shared credentials in the password manager, hardware tokens, building badges.
2. **High-risk only: watch for data staging.** Check DLP and file activity for the last 30 days (mass downloads, uploads to personal storage, forwarding to personal mail). Report findings to HR and Legal, not to the leaver's manager directly.
3. **Owned objects**: transfer ownership of app registrations, groups, Teams and shared mailboxes to the manager or team before disable. Orphaned owners break things later.
4. **Shared secrets**: list any shared passwords, API keys or certificates the leaver knew. Schedule rotation for the day after exit.

### B. At the cut-off time

5. **Disable and revoke** (hybrid: disable in on-prem AD first, then cloud, or the sync will re-enable).
   ```powershell
   Connect-MgGraph -Scopes "User.ReadWrite.All"
   # ⚠️
   Update-MgUser -UserId <user@contoso.example> -AccountEnabled:$false
   Revoke-MgUserSignInSession -UserId <user@contoso.example>
   ```
   ```powershell
   # On-prem AD (hybrid) ⚠️
   Disable-ADAccount -Identity <samaccountname>
   ```
   ```bash
   # Okta (if Okta is the IdP) ⚠️ deactivation de-provisions downstream apps that use provisioning
   curl -s -X POST -H "Authorization: SSWS <api-token>" -H "Accept: application/json" \
     "https://<org>.okta.com/api/v1/users/<user-id>/lifecycle/deactivate"
   ```
6. **Cloud console and keys.**
   ```bash
   # AWS: list, then deactivate access keys for an IAM user (prefer SSO, but find the leftovers)
   aws iam list-access-keys --user-name <iam-user>
   # ⚠️
   aws iam update-access-key --user-name <iam-user> --access-key-id <key-id> --status Inactive
   aws iam delete-login-profile --user-name <iam-user>
   ```
   ```bash
   # Code hosting org membership ⚠️
   gh api -X DELETE /orgs/<org>/members/<username>
   ```
7. **Mailbox and files.**
   - Convert to shared mailbox or set forwarding to the manager for a fixed period (30 to 90 days), per policy. Do not forward to the leaver's personal address.
   - Grant manager access to OneDrive / Drive contents for the retention period.
   - Set an auto-reply naming the new contact (no personal details).
8. **Devices.** Collect hardware. If not returned within 5 days, lock via MDM and follow [lost-device](lost-device.md) from step 5. For BYOD, issue a selective wipe of org data.
9. **MFA methods.** Remove registered methods and any hardware token assignment, so the account cannot be self-reset if re-enabled by mistake.
10. **Licences.** Remove after the mailbox retention decision is executed, not before (removing a licence early can start mailbox deletion).

### C. After exit

11. **Rotate shared secrets** listed in step 4.
12. **Reconcile.** Day +1: no successful sign-ins; all accounts from step 1 disabled or removed.
    ```kql
    SigninLogs
    | where TimeGenerated > datetime(<cutoff-utc>)
    | where UserPrincipalName =~ "<user@contoso.example>" and ResultType == "0"
    ```
13. **Delete** the account after the retention period in the records policy (often 30 to 90 days), once mailbox and files are handled.

## Weekly reconciliation (catches what tickets miss)

```powershell
# Enabled accounts whose HR end date has passed (needs employeeLeaveDateTime populated by HR provisioning)
# Reading employeeLeaveDateTime needs User-LifeCycleInfo.Read.All; delegated, the signed-in admin also needs Lifecycle Workflows Administrator or Global Reader.
# Writing it needs User-LifeCycleInfo.ReadWrite.All and (delegated) Global Administrator. Lifecycle Workflows that act on it need a Microsoft Entra ID Governance licence.
Connect-MgGraph -Scopes "User.Read.All","User-LifeCycleInfo.Read.All"
Get-MgUser -All -Filter "accountEnabled eq true" -Property UserPrincipalName,EmployeeLeaveDateTime |
  Where-Object { $_.EmployeeLeaveDateTime -and $_.EmployeeLeaveDateTime -lt (Get-Date) } |
  Select-Object UserPrincipalName, EmployeeLeaveDateTime
```
If `employeeLeaveDateTime` is not populated, compare the HR leaver export with enabled accounts on employee ID.

## Verification

- [ ] IdP account disabled, sessions revoked, time recorded.
- [ ] Every item from step 1 is disabled, removed or transferred.
- [ ] No successful sign-ins after cut-off.
- [ ] Hardware returned or locked.
- [ ] Shared secrets rotated.
- [ ] Offboarding SLA met (feeds the monthly metric).

## Rollback

| Situation | Action |
|---|---|
| Wrong person offboarded | Re-enable account (`Update-MgUser -AccountEnabled:$true`), restore group memberships from the step 1 export, re-register MFA with a temporary access pass, raise a postmortem |
| Leaver rehired or contract extended | Treat as a new joiner with fresh access approval, not a restore of old access |

## Evidence to keep

- HR leaver record reference and cut-off time.
- Access list export from step 1 (this proves completeness to auditors).
- Disable / revoke timestamps from the directory audit log.
- Device return or lock record.
- Secret rotation tickets.
