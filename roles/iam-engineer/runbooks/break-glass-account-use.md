# Runbook: break-glass (emergency access) account use

Purpose: set up, use, and test emergency access accounts so the tenant can be recovered when normal admin access fails, without those accounts becoming a standing risk.
Use when: all normal admins are locked out (CA misconfiguration, MFA provider outage, federation failure, IdP-wide incident), or for the quarterly test.

Owner: IAM engineering. Custodians: two named roles (e.g. Head of IT and Security Lead), not the same people who use admin accounts daily. Anchors: NIST SP 800-53 AC-2, AC-6(5), CP-2; ISO/IEC 27001:2022 A.8.2, A.5.29; SOC 2 CC6.1, A1.2.

---

## Design (verify once, then at each quarterly test)

| Item | Requirement |
|---|---|
| Count | 2 accounts, Entra ID; 1 in Okta if Okta is the primary IdP (Okta Super Admin, local to Okta, not federated) |
| Type | Cloud-only, `<tenant>.onmicrosoft.com` domain, not synced, not federated, no mailbox licence |
| Role | Permanent Global Administrator (the only permanent T0 assignments allowed) |
| Authentication | FIDO2 security keys: 2 keys per account, stored in separate safes at separate sites. Microsoft requires MFA for admin portals, so a password-only break-glass account no longer works; FIDO2 or certificate-based auth is the supported path |
| Password | Long random (> 30 chars), split in two halves held by different custodians, or stored in an offline sealed envelope; never in the corporate password manager that depends on the same IdP |
| CA | Excluded from all CA policies via `grp-ca-excl-breakglass`, included in one dedicated policy requiring phishing-resistant authentication strength |
| Monitoring | SIEM alert on any sign-in (success or failure) by either account, paging security on-call |
| Naming | Non-obvious names, no "admin" or "emergency" in UPN; documented in the custody record |

Alert rule (Sentinel analytics, run every 5 min):
```kusto
SigninLogs
| where UserId in ("<breakglass-1-object-id>", "<breakglass-2-object-id>")
| project TimeGenerated, UserPrincipalName, IPAddress, AppDisplayName, ResultType, ResultDescription, LocationDetails
```
Also alert on changes to the accounts themselves:
```kusto
AuditLogs
| where tostring(TargetResources) has_any ("<breakglass-1-object-id>", "<breakglass-2-object-id>")
| project TimeGenerated, OperationName, InitiatedBy, Result
```
If logs leave Entra only via diagnostic settings, a tenant-level outage may delay the alert; keep a second path (Entra built-in alerts or an external log copy).

---

## A. Emergency use

### Trigger
- No working T0 admin can sign in, and the incident lead (or the most senior available of CISO / Head of IT) authorises use. Record who authorised and when.

### Preconditions
- Incident ticket open. A second person present (in person or on a recorded call) for the whole session: two-person rule.
- Security on-call informed that the break-glass alert will fire and it is expected.

### Steps
1. Custodians retrieve one FIDO2 key (and password halves if used) from the safe. Log retrieval time in the custody record.
2. Sign in from a clean, known device on an InPrivate/incognito window to `https://entra.microsoft.com`.
3. Do the minimum fix only. Common fixes:
   - CA lockout: set the offending policy to report-only or off ⚠️
     ```powershell
     Connect-MgGraph -Scopes "Policy.Read.All","Policy.ReadWrite.ConditionalAccess"
     Get-MgIdentityConditionalAccessPolicy -All | Select-Object Id, DisplayName, State, ModifiedDateTime | Sort-Object ModifiedDateTime -Descending
     Update-MgIdentityConditionalAccessPolicy -ConditionalAccessPolicyId <policy-id> -State enabledForReportingButNotEnforced
     ```
   - Federation failure (on-prem ADFS or third-party IdP down): convert the domain to managed authentication only if password hash sync is already on; otherwise wait for the federation provider. This is a major change: record a decision in the ticket.
   - All PIM approvers unavailable: assign an eligible role directly to a named admin for a fixed short window via PIM (time-bound active assignment), not permanent.
4. Hand back to normal admins as soon as one can sign in. Sign out of the break-glass session.
5. Write down every change made, with timestamps, in the ticket.

### After use (same day)
1. Review the sign-in and audit logs for the break-glass account for the session; confirm every action matches the ticket.
2. Rotate the password. Re-seal the key and password; record in custody log.
3. If a key left the safe for more than the session or was used on an untrusted device, remove and re-register it ⚠️:
   ```powershell
   Get-MgUserAuthenticationFido2Method -UserId <breakglass-object-id>
   Remove-MgUserAuthenticationFido2Method -UserId <breakglass-object-id> -Fido2AuthenticationMethodId <method-id>
   ```
4. Revert temporary fixes (re-enable CA policy after correcting it, remove temporary role assignment).
5. Hold a short review; add to [incident postmortem](../../../shared/incident-postmortem.md).

---

## B. Quarterly test

Quarterly is a suggested default, tune to your environment (test at least after any CA, authentication methods or federation change).

### Steps
1. Announce the test window to security on-call (or do it unannounced as a detection test, with the security lead's agreement).
2. Custodians retrieve each key in turn; sign in with each account.
3. Confirm: sign-in succeeds; alert fires within [10] minutes and reaches the on-call pager; no CA policy blocked it.
4. Run read-only checks while signed in:
   ```powershell
   Get-MgUser -UserId <breakglass-upn> -Property "accountEnabled,onPremisesSyncEnabled,assignedLicenses" | Format-List
   Get-MgRoleManagementDirectoryRoleAssignment -Filter "principalId eq '<breakglass-object-id>'"
   Get-MgGroupMember -GroupId <ca-excl-breakglass-group-id> | Select-Object Id
   ```
   Expected: enabled, not synced, no licences, Global Administrator assignment present, both accounts (and only them) in the exclusion group.
5. Confirm every CA policy excludes the group:
   ```powershell
   Get-MgIdentityConditionalAccessPolicy -All | Where-Object { $_.Conditions.Users.ExcludeGroups -notcontains '<ca-excl-breakglass-group-id>' } | Select-Object DisplayName, State
   ```
   Expected output: only the dedicated break-glass policy.
6. Sign out; return keys; log in custody record.

### Verification
- [ ] Both accounts signed in successfully.
- [ ] Alert received by on-call within target time.
- [ ] Exclusion group contains exactly the break-glass accounts.
- [ ] Custody log signed by both custodians.

### Rollback
Test is read-only. If the test sign-in failed: fix the cause the same day (expired key registration, CA policy missing exclusion, account disabled) and re-test; until fixed, treat as a P2 risk with the CISO informed.

## Evidence to keep
- Custody log (retrieval and return times, who).
- Sign-in log entries and the alert record for each use or test.
- Change list during emergency use with approver.
- Quarterly test record with the verification checklist.
