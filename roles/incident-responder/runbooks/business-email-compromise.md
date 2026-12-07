---
title: Business Email Compromise
role: incident-responder
type: runbook
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Business Email Compromise

Takes back a compromised Microsoft 365 mailbox, removes the attacker's rules and forwarding, and works out who was targeted.

Use when: a mailbox is sending fraud or phishing, payment details were changed by email, or hidden inbox rules or external forwarding are found.

ATT&CK: T1078.004 Valid Accounts: Cloud Accounts, T1114.003 Email Forwarding Rule, T1564.008 Email Hiding Rules, T1534 Internal Spearphishing, T1528 Steal Application Access Token.

## Trigger

- Finance or a partner reports a changed bank detail or an odd payment request.
- Alerts on suspicious inbox rules, external forwarding, or risky sign-in for a mailbox owner.
- Recipients report phishing from an internal address.

## Preconditions

- Exchange Online PowerShell (`ExchangeOnlineManagement` module) and Microsoft Graph PowerShell installed.
- Roles: Exchange administrator or equivalent read and write, plus User Administrator for session revocation.
- Unified audit logging is on (confirm with `Get-AdminAuditLogConfig | Select-Object UnifiedAuditLogIngestionEnabled`).

## Steps

1. Call finance first if money may move. Ask them to hold or recall any payment changed or requested by email in the last 30 days and to verify by phone using a number from the vendor master file, not from the email.
2. Preserve current mailbox state before changing it:

   ```powershell
   Connect-ExchangeOnline
   Get-InboxRule -Mailbox <upn> | Format-List * > ir-<case-id>-inboxrules.txt
   Get-Mailbox -Identity <upn> | Select-Object ForwardingSmtpAddress, ForwardingAddress, DeliverToMailboxAndForward > ir-<case-id>-forwarding.txt
   Get-MailboxPermission -Identity <upn> | Where-Object { $_.User -notlike "NT AUTHORITY*" } > ir-<case-id>-mbxperms.txt
   ```

   Hash the files and log them in the [chain of custody](../templates/evidence-chain-of-custody.md).
3. ⚠️ Contain identity (the evidence export in step 2 is the record of prior state):

   ```powershell
   Connect-MgGraph -Scopes "User.ReadWrite.All","User.RevokeSessions.All","UserAuthenticationMethod.Read.All"
   Update-MgUser -UserId <upn> -AccountEnabled:$false
   Revoke-MgUserSignInSession -UserId <upn>
   Get-MgUserAuthenticationMethod -UserId <upn>
   ```

   Note any authentication method registered during the attack window; remove it in the Entra admin center.
4. ⚠️ Contain mail flow. Disable (not delete) attacker rules so they remain as evidence, and clear forwarding. Add `-WhatIf` to each command first to preview:

   ```powershell
   Disable-InboxRule -Mailbox <upn> -Identity "<rule-name>"
   Set-Mailbox -Identity <upn> -ForwardingSmtpAddress $null -ForwardingAddress $null -DeliverToMailboxAndForward $false
   ```

   Also check org-level transport rules for anything created in the window: `Get-TransportRule | Select-Object Name, State, WhenChanged`.
5. Find how they got in and what they did. In Sentinel:

   ```kusto
   SigninLogs
   | where TimeGenerated > ago(30d) and UserPrincipalName =~ "<upn>"
   | project TimeGenerated, IPAddress, Location, AppDisplayName, ClientAppUsed, UserAgent, ResultType, AuthenticationRequirement
   | order by TimeGenerated asc
   ```

   ```kusto
   OfficeActivity
   | where TimeGenerated > ago(30d) and UserId =~ "<upn>"
   | where Operation in ("New-InboxRule", "Set-InboxRule", "UpdateInboxRules", "Set-Mailbox", "MailItemsAccessed", "Send", "SendAs", "SendOnBehalf", "HardDelete", "SoftDelete")
   | summarize Count = count(), First = min(TimeGenerated), Last = max(TimeGenerated) by Operation, ClientIP
   ```

   Sign-ins via a token replay or adversary-in-the-middle proxy often show a successful sign-in with MFA satisfied from an unfamiliar IP shortly after the user clicked a link. Look for an OAuth app consent in the same window:

   ```kusto
   AuditLogs
   | where TimeGenerated > ago(30d) and OperationName == "Consent to application"
   | where tostring(InitiatedBy.user.userPrincipalName) =~ "<upn>"
   | project TimeGenerated, TargetResources, Result
   ```

6. Scope outbound damage: what the attacker sent.

   ```powershell
   Get-MessageTraceV2 -SenderAddress <upn> -StartDate <start-utc> -EndDate <end-utc> | Select-Object Received, RecipientAddress, Subject, Status
   ```

   One query covers at most 10 days within the last 90; split longer windows into 10-day calls.

   ```kusto
   EmailEvents
   | where Timestamp > ago(30d) and SenderFromAddress =~ "<upn>"
   | summarize Recipients = dcount(RecipientEmailAddress) by Subject, bin(Timestamp, 1h)
   ```

   Notify internal and external recipients of fraudulent messages through the comms lead.
7. Purge phishing sent from the account to internal recipients using Defender XDR **Take action > Soft delete** on the message results in Threat Explorer or advanced hunting. ⚠️ Run on a reviewed result set only.
8. If `MailItemsAccessed` shows reads, list which items were accessed and pass to counsel through the [notification decision record](../templates/notification-decision-record.md).
9. Recover: reset password, issue Temporary Access Pass after identity verification, re-register MFA (phishing-resistant method where possible), re-enable account, monitor for 14 days.

## Verification

- `Get-InboxRule` shows no enabled attacker rules; forwarding fields empty.
- No successful sign-ins from attacker IPs after revocation time.
- Revoked or removed OAuth consent no longer appears for the user.
- Finance confirms payment holds or recalls.

## Rollback

- `Enable-InboxRule -Mailbox <upn> -Identity "<rule-name>"` if a disabled rule turns out to be the user's own.
- `Update-MgUser -UserId <upn> -AccountEnabled:$true` once recovery steps are done.

## Evidence to keep

- Inbox rule, forwarding and permission exports from step 2.
- Sign-in, OfficeActivity, AuditLogs and message trace exports with hashes.
- Finance correspondence on payment holds (counsel may want it privileged).

## Escalate when

- Money left the organization: executive sponsor and counsel immediately; bank recall windows are short.
- More than one mailbox compromised, or an admin mailbox: Sev 1, treat as tenant compromise and run [cloud-account-compromise](cloud-account-compromise.md).
- `MailItemsAccessed` shows access to mail containing personal or regulated data.
