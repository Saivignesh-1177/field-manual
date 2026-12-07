# Runbook: suspicious login

Decide fast whether a flagged sign-in is the real user or an attacker, contain if needed, and hand a clean timeline to incident response.

Use when: Entra ID Protection raises a risky sign-in or risky user, the SIEM fires impossible travel or unfamiliar location, a user reports an MFA prompt they did not start, or a phishing case shows credential entry.

| Field | Value |
|---|---|
| Owner | Information Security Analyst (first triage) |
| Escalation | Incident Responder when compromise is confirmed or likely; IAM Engineer for admin or service accounts |
| SLA | High risk: contain within 30 min. Medium: triage within 4 h. (Suggested defaults, tune to your environment.) |
| Controls | NIST SP 800-53 AC-7, IA-2, IR-4, SI-4, AU-6; ISO/IEC 27001:2022 A.5.25, A.8.5, A.8.16 |

For admin accounts, break-glass accounts or workload identities, stop here and follow the IAM [compromised account runbook](../../iam-engineer/runbooks/compromised-account.md).

## Preconditions

- [ ] Graph scopes: `AuditLog.Read.All`, `IdentityRiskyUser.Read.All`, `UserAuthenticationMethod.Read.All` (read); `User.ReadWrite.All`, `IdentityRiskyUser.ReadWrite.All`, `UserAuthenticationMethod.ReadWrite.All` (contain).
- [ ] Exchange Online PowerShell for mailbox checks.
- [ ] A known-good way to reach the user that does not depend on their account (phone number from HR record, manager).

## Steps

1. **Collect the alert facts**: user, time (UTC), IP, country, app, client, device ID, risk detection type (e.g. anonymous IP, unfamiliar sign-in properties, anomalous token, password spray, MFA fatigue report).
2. **Pull recent sign-ins** (last 7 days) and compare with the user's normal pattern.
   ```powershell
   Connect-MgGraph -Scopes "AuditLog.Read.All","IdentityRiskyUser.Read.All","UserAuthenticationMethod.Read.All"
   Get-MgAuditLogSignIn -Filter "userPrincipalName eq '<user@contoso.example>' and createdDateTime ge <yyyy-mm-ddT00:00:00Z>" -All |
     Select-Object CreatedDateTime, IpAddress, @{n='Country';e={$_.Location.CountryOrRegion}}, AppDisplayName, ClientAppUsed,
       @{n='Device';e={$_.DeviceDetail.DisplayName}}, @{n='Managed';e={$_.DeviceDetail.IsManaged}}, ConditionalAccessStatus, @{n='Error';e={$_.Status.ErrorCode}}
   ```
   ```kql
   SigninLogs
   | where TimeGenerated > ago(7d) and UserPrincipalName =~ "<user@contoso.example>"
   | summarize Count = count(), Success = countif(ResultType == "0"), First = min(TimeGenerated), Last = max(TimeGenerated)
       by IPAddress, tostring(LocationDetails.countryOrRegion), AppDisplayName, tostring(DeviceDetail.operatingSystem)
   | order by First asc
   ```
3. **Look for attacker footprints.** Any one of these moves the case to "likely compromise":
   - New MFA method added near the suspicious sign-in:
     ```powershell
     Get-MgUserAuthenticationMethod -UserId <user@contoso.example>
     Get-MgAuditLogDirectoryAudit -Filter "targetResources/any(t:t/userPrincipalName eq '<user@contoso.example>') and activityDateTime ge <yyyy-mm-ddT00:00:00Z>" |
       Select-Object ActivityDateTime, ActivityDisplayName, @{n='By';e={$_.InitiatedBy.User.UserPrincipalName}}
     ```
   - New inbox rules, forwarding, or delegate access:
     ```powershell
     Connect-ExchangeOnline
     Get-InboxRule -Mailbox <user@contoso.example> | Select-Object Name, Enabled, ForwardTo, RedirectTo, DeleteMessage, MoveToFolder, SubjectContainsWords
     Get-Mailbox <user@contoso.example> | Select-Object ForwardingSmtpAddress, ForwardingAddress, DeliverToMailboxAndForward
     Get-MailboxPermission <user@contoso.example> | Where-Object { $_.User -notlike "NT AUTHORITY*" }
     ```
   - OAuth consent to an unfamiliar app:
     ```powershell
     Get-MgUserOauth2PermissionGrant -UserId <user-object-id> | Select-Object ClientId, Scope, ConsentType
     ```
   - Session token used from two IPs or countries within minutes (token theft / AiTM).
4. **Contact the user** through the known-good channel. Ask: were you travelling, on a VPN, using a new device, did you approve an MFA prompt you did not start, did you enter your password on a page from an email? Do not ask by email or chat to the possibly compromised account.
5. **Decide.**

   | Finding | Verdict | Next |
   |---|---|---|
   | User confirms, matches travel / VPN, no footprints | Benign | Dismiss risk, close (step 9) |
   | User unsure, no footprints, no success from odd IP | Suspicious | Revoke sessions, require password change, monitor 7 days |
   | Successful sign-in from unexplained IP, or any footprint in step 3 | Compromised | Contain (step 6), escalate (step 7) |
   | User approved an MFA prompt they did not start | Compromised | Contain, escalate |

6. **Contain** (compromised or suspicious).
   ```powershell
   Connect-MgGraph -Scopes "User.ReadWrite.All","IdentityRiskyUser.ReadWrite.All","UserAuthenticationMethod.ReadWrite.All"
   # ⚠️ 1. Block sign-in if active misuse is under way (stops new sign-ins while you clean up)
   Update-MgUser -UserId <user@contoso.example> -AccountEnabled:$false
   # ⚠️ 2. Revoke refresh tokens and sessions
   Revoke-MgUserSignInSession -UserId <user@contoso.example>
   # ⚠️ 3. Mark compromised so risk-based policies apply
   Confirm-MgRiskyUserCompromised -UserIds <user-object-id>
   ```
   - Remove attacker-added MFA methods (for an authenticator app):
     ```powershell
     # ⚠️
     Remove-MgUserAuthenticationMicrosoftAuthenticatorMethod -UserId <user@contoso.example> -MicrosoftAuthenticatorAuthenticationMethodId <method-id>
     ```
     Use the matching `Remove-MgUserAuthentication<Type>Method` cmdlet for phone, FIDO2 or software OATH methods.
   - ⚠️ Remove malicious inbox rules: `Remove-InboxRule -Mailbox <user@contoso.example> -Identity "<rule-name>"` (export first: `Get-InboxRule -Mailbox <user@contoso.example> | Export-Clixml .\inboxrules-<case-id>.xml`).
   - ⚠️ Remove forwarding: `Set-Mailbox <user@contoso.example> -ForwardingSmtpAddress $null -DeliverToMailboxAndForward $false`.
   - Block the attacker IPs in a named location used by a block policy, or in the network edge.
   - Reset the password through the service desk with identity verification, then re-enable the account. With a temporary access pass if all MFA methods were removed.
7. **Escalate** to the Incident Responder with the timeline when compromised. They own the hunt for what the attacker did (mail read, files downloaded, internal phishing sent from the account).
8. **Check for internal spread.** Mail sent from the account during the window:
   ```kql
   EmailEvents
   | where Timestamp between (datetime(<first-bad-signin>) .. datetime(<containment-time>))
   | where SenderFromAddress =~ "<user@contoso.example>"
   | project Timestamp, RecipientEmailAddress, Subject, EmailDirection
   ```
   If phishing went out from the account, open a [phishing case](phishing-report.md) and purge.
9. **Close or dismiss.** For benign: `Invoke-MgDismissRiskyUser -UserIds <user-object-id>` and record the reason. For tuning (e.g. a corporate VPN egress flagged as anonymous), raise a named-location change through [change request](../../../shared/change-request.md).

## Verification

- [ ] No successful sign-ins from attacker IPs after containment time.
- [ ] Only user-confirmed MFA methods remain.
- [ ] No unknown inbox rules, forwarding, delegates, or OAuth grants.
- [ ] Risk state shows `confirmedCompromised` then `remediated` after password reset, or `dismissed` for benign.

## Rollback

| Action | Undo |
|---|---|
| Disabled account | `Update-MgUser -UserId <upn> -AccountEnabled:$true` after reset |
| Removed a legitimate MFA method | User re-registers with temporary access pass |
| Removed a legitimate inbox rule | Re-create from the exported Clixml |
| Confirmed compromise in error | Dismiss risk and note in case |

## Evidence to keep

- Sign-in export for the window (CSV) and KQL queries used.
- Directory audit entries for method changes.
- Inbox rule export before removal.
- User conversation notes (time, channel, answers).
- Containment action times.
