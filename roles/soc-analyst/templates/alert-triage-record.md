---
title: Alert Triage Record
role: soc-analyst
type: template
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Alert Triage Record

A fixed structure for recording what you checked on an alert, what you found and why you reached your verdict.

Use when: any alert is picked up from the queue. Fill it as you go, not at the end.

> Paste query text and a summary of the results, not screenshots only. Times in UTC. If a field does not apply, write "n/a" and why. A reviewer should be able to reach the same verdict from this record alone.

## Template

```text
Case ID:                <case-id>
Alert ID / rule name:   <alert-id> / <rule-name>
Severity (as fired):    <low|medium|high|critical>
Severity (after triage):<low|medium|high|critical>
Analyst:                <analyst-handle>
Picked up (UTC):        <yyyy-mm-dd hh:mm>
Zone:                   <Identity|Network|Data|Workload|Detection & Response|Governance|Delivery|AI Systems>
ATT&CK technique(s):    <Txxxx.xxx>

1. Alert summary (one sentence, your words)
   <what the rule says happened>

2. Entities
   User(s):     <upn>
   Host(s):     <device-name / device-id>
   IP(s):       <ip>  (owner / ASN / reputation)
   Cloud:       <tenant-id | subscription-id | account-id>
   App / file:  <app-name | sha256>

3. Context checks
   [ ] Is the user privileged?                         <yes/no + role>
   [ ] Is the asset critical (crown jewel list)?       <yes/no>
   [ ] Known change, travel or maintenance?            <ticket or source of confirmation>
   [ ] Prior alerts on these entities in 30 days?       <count + case ids>

4. Queries run and results
   Q1: <query or link to saved query>
       Result: <short summary, counts, key rows>
   Q2: ...

5. Verdict
   <True positive | Benign true positive | False positive | Undetermined>
   Reason: <the evidence that decides it, 2-4 lines>

6. Actions taken (pre-approved list only)
   <time UTC> <action> <target> <result>

7. Next step
   <close | escalate (escalation note id) | monitor until <time>>

8. Tuning feedback (if FP or BTP)
   <what made it fire, suggested exclusion with data>
```

## Worked example

```text
Case ID:                SOC-2026-11873
Alert ID / rule name:   7f3c2a10 / Atypical travel - Entra ID Protection
Severity (as fired):    medium
Severity (after triage):high
Analyst:                soc-l1-02
Picked up (UTC):        2026-12-03 02:14
Zone:                   Identity
ATT&CK technique(s):    T1078.004

1. Alert summary
   user@contoso.example signed in from Lisbon at 01:52 after a London sign-in at 00:31.

2. Entities
   User(s):     user@contoso.example
   Host(s):     none for the Lisbon sign-in (unregistered device)
   IP(s):       203.0.113.45 (hosting provider ASN, not on corporate egress list)
                198.51.100.20 (ExampleCo London office egress)
   Cloud:       tenant <tenant-id>
   App / file:  Office 365 Exchange Online, browser user agent

3. Context checks
   [x] Privileged?           no (Finance analyst)
   [x] Critical asset?       mailbox has payment approvals: treated as sensitive
   [x] Known travel?         HR travel calendar shows no travel; manager not yet reached
   [x] Prior alerts?         0 in 30 days

4. Queries run and results
   Q1: union SigninLogs, AADNonInteractiveUserSignInLogs for user1, last 7d (cheatsheet section 2)
       Result: 41 sign-ins from 198.51.100.20, compliant device. 3 from 203.0.113.45,
       ResultType 0, single-factor satisfied by token claim, no device id.
   Q2: Other users from 203.0.113.45, 14d
       Result: 2 more users, both failed 50126. Suggests a campaign.
   Q3: AuditLogs initiated by user1 after 01:52
       Result: "User registered security info" at 01:58 (new authenticator app).

5. Verdict
   True positive. Successful sign-in from hosting IP with no device, followed by a new
   MFA method within 6 minutes, and the same IP tried two other accounts.

6. Actions taken
   02:31 Revoke-MgUserSignInSession user@contoso.example    OK
   02:33 Removed authenticator method registered 01:58    OK (method id recorded)
   02:35 Update-MgUser -AccountEnabled:$false              OK (prior state: enabled)

7. Next step
   Escalated: ESC-2026-0419 to on-call incident responder at 02:40.

8. Tuning feedback
   n/a (true positive)
```

## Done when

- [ ] Every entity has an owner or reputation note
- [ ] Each query is reproducible (text or saved query link) with a result summary
- [ ] Verdict uses one of the four allowed values and cites specific evidence
- [ ] Every action has a UTC time, target and result, and was on the pre-approved list
- [ ] Next step is set; if escalated, the escalation note id is filled in
- [ ] FP or BTP verdicts include tuning feedback with data
