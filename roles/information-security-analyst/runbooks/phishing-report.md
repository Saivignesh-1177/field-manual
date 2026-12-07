# Runbook: user-reported phishing

Take a reported message from "someone clicked report" to purged, blocked, scoped, and closed or escalated.

Use when: a user reports a suspicious email, chat message, QR code or call-back request, or the mail filter raises a post-delivery alert.

| Field | Value |
|---|---|
| Owner | Information Security Analyst |
| Escalation | Incident Responder on call (see escalation criteria, step 8) |
| SLA | Triage start within 30 min (business hours); purge within 60 min of verdict (suggested defaults, tune to your environment, as are the 50-click, 20-recipient and 30-day block thresholds below) |
| Record | [templates/phishing-triage-record.md](../templates/phishing-triage-record.md) |
| Controls | NIST SP 800-53 IR-4, IR-5, SI-8; ISO/IEC 27001:2022 A.5.24, A.5.25, A.6.8 |

## Trigger

- Report button submission, forward to the phishing mailbox, service desk ticket, or a Defender "email reported by user" / "post-delivery" alert.

## Preconditions

- [ ] Roles: Security Reader for triage; Security Operator or Data Investigator / eDiscovery role with Search And Purge for purge.
- [ ] Sandbox or URL detonation service available. Do not open links or attachments on your workstation.
- [ ] Simulation sender list to hand (so simulations are closed fast without analysis).

## Steps

1. **Open a case** and start the [triage record](../templates/phishing-triage-record.md). Note reported time (UTC).
2. **Check if it is a simulation.** Compare sender and URL with the current simulation list. If it is: mark "Simulation", thank the reporter, close. Stop here.
3. **Pull the original** as .eml/.msg from the report mailbox or the Defender submissions page. Do not rely on a forwarded copy: forwarding strips headers.
4. **Read the headers.** Record SPF/DKIM/DMARC results, Return-Path, Reply-To, originating IP. A forwarded or reported copy may show our own server results; use the original.
5. **Analyse content safely.**
   - URLs: submit to sandbox; record landing page, whether it collects credentials, and whether it proxies to a real login (AiTM).
   - Attachments: get the SHA256, look it up, then detonate in sandbox.
   - Payment requests: compare bank details and contact details with the supplier master record.
6. **Decide verdict:** Malicious, Suspicious, Spam, or Legitimate. When in doubt between Malicious and Suspicious, treat as Malicious.
7. **Scope the campaign.**
   ```kql
   EmailEvents
   | where Timestamp > ago(3d)
   | where SenderFromAddress == "<sender>" or Subject has "<distinct-phrase>" or NetworkMessageId == "<id>"
   | summarize Recipients = dcount(RecipientEmailAddress), Inbox = countif(DeliveryLocation == "Inbox/folder") by SenderFromAddress, Subject
   ```
   ```kql
   UrlClickEvents
   | where Timestamp > ago(3d) and Url has "<malicious-domain>"
   | summarize Clicks = count(), ClickedThrough = countif(IsClickedThrough) by AccountUpn
   ```
   Note recipients, clickers, and anyone who replied (message trace for mail sent to the attacker address).
8. **Escalation check.** Escalate to the Incident Responder now, then continue containment in parallel, if any of:
   - a user entered credentials and a later sign-in from attacker infrastructure succeeded;
   - an attachment was executed or macros enabled;
   - an admin, finance or executive account is involved;
   - a payment was made or bank details changed;
   - the message came from a real supplier or internal account (they are compromised upstream);
   - more than 50 clicks.
9. **Payment fraud only.** Tell finance to hold the payment. Verify with the supplier using the phone number already in the supplier master record, never the one in the mail. If money left, finance calls the bank's fraud line immediately: recall windows are hours, not days.
10. **Purge.** Dry run first:
    ```powershell
    Connect-IPPSSession
    New-ComplianceSearch -Name "phish-<case-id>" -ExchangeLocation All -ContentMatchQuery '(From:<sender>) AND (Subject:"<subject>")'
    Start-ComplianceSearch -Identity "phish-<case-id>"
    Get-ComplianceSearch -Identity "phish-<case-id>" | Select-Object Status, Items
    ```
    Check the item count matches step 7. If it is much larger, the query is too broad: narrow it before purging.
    ```powershell
    # ⚠️ Moves matching items to Recoverable Items
    New-ComplianceSearchAction -SearchName "phish-<case-id>" -Purge -PurgeType SoftDelete
    Get-ComplianceSearchAction -Identity "phish-<case-id>_Purge" | Select-Object Status, Results
    ```
    Or use Defender Explorer / Threat Explorer "Take action > Move to deleted items" which logs the action against the messages.
11. **Block.**
    ```powershell
    Connect-ExchangeOnline
    Get-TenantAllowBlockListItems -ListType Sender   # preview existing entries, avoid duplicates
    # ⚠️
    New-TenantAllowBlockListItems -ListType Sender -Block -Entries "<sender-domain>" -ExpirationDate (Get-Date).AddDays(30)
    New-TenantAllowBlockListItems -ListType Url -Block -Entries "<malicious-domain>/*" -ExpirationDate (Get-Date).AddDays(30)
    ```
    Add file hashes to EDR indicators if an attachment was malicious. Add the domain to the web proxy / DNS filter blocklist.
12. **Handle the clickers.** For each user who clicked a credential page: follow [suspicious-login](suspicious-login.md) from step 3 (revoke, reset, check MFA methods and inbox rules). For each user who ran an attachment: isolate the device in EDR and hand to IR.
13. **Communicate.** Thank the reporter. If more than about 20 users received it and some may not have seen the purge, send a short notice: what it looked like, "do not interact", "report if you did".
14. **Close.** Fill dwell time, raise filter or detection gap tickets, link campaign ID.

## Verification

- [ ] Purge action status is Completed (`Get-ComplianceSearchAction`), and EmailEvents / Threat Explorer shows the latest delivery location as Deleted items or Quarantine for every recipient. Do not expect a re-run content search to return 0: soft-deleted items sit in Recoverable Items, which content search still covers.
- [ ] Test URL resolves to block page on a managed device.
- [ ] No successful sign-ins from the attacker IPs after revocation time:
  ```kql
  SigninLogs
  | where TimeGenerated > datetime(<revocation-time-utc>)
  | where IPAddress in ("<ip1>","<ip2>") and ResultType == "0"
  ```

## Rollback

| Action | How to undo |
|---|---|
| Purged a legitimate message | Restore from Recoverable Items per mailbox (user can recover from "Recover deleted items"; admin via eDiscovery). This is why SoftDelete is the default. |
| Blocked a legitimate sender or URL | `Remove-TenantAllowBlockListItems -ListType Sender -Entries "<entry>"` (or `-Ids`), then notify the business owner |
| Password reset on a non-compromised user | No undo; tell the user why |

## Evidence to keep

- Original message (.eml/.msg) and its SHA256.
- Sandbox report.
- Content search name, query, item count before and after.
- Block list entries with expiry.
- KQL queries and result exports.
- Completed triage record.
