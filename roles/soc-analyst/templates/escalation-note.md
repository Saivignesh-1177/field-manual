---
title: Escalation Note
role: soc-analyst
type: template
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Escalation Note

A short hand-off that lets an incident responder act within five minutes without redoing your triage.

Use when: a case meets an escalation trigger (confirmed compromise, privileged account, more than one victim, action needed outside the pre-approved list, or you are unsure and the clock matters).

> Lead with the ask. Keep it under one screen. Facts and inferences are labelled separately. Link the triage record for detail. Send it in the IR channel and page the on-call, do not rely on the channel alone.

## Template

```text
ESCALATION <esc-id>    Case: <case-id>    Sent (UTC): <time>    From: <analyst-handle>
To: <on-call incident responder>    Severity proposed: <SEV1|SEV2|SEV3|SEV4>

ASK
  <what you need from the responder: decision, approval, action, or take ownership>

WHAT WE KNOW (facts, with source)
  - <time UTC> <event> (<table/tool>)
  - ...

WHAT WE THINK (inferences, with confidence)
  - <inference> (confidence: low|medium|high, because ...)

SCOPE SO FAR
  Users:  <list>     Hosts: <list>     Cloud: <account/subscription>    Data: <what may be exposed>

ACTIONS ALREADY TAKEN
  - <time UTC> <action> <result>

NOT YET DONE / OPEN QUESTIONS
  - <item>

ATTACHMENTS
  Triage record: <link>    Saved queries: <link>    Evidence folder: <link>
```

## Worked example

```text
ESCALATION ESC-2026-0419    Case: SOC-2026-11873    Sent (UTC): 2026-12-03 02:40    From: soc-l1-02
To: IR on-call    Severity proposed: SEV2

ASK
  Take ownership. Decide whether to block 203.0.113.0/24 tenant-wide in Conditional Access
  and whether to start a mailbox rule and payment review (outside SOC pre-approved list).

WHAT WE KNOW
  - 01:52 user@contoso.example successful sign-in from 203.0.113.45, no device id (SigninLogs)
  - 01:58 new authenticator app registered for user1 (AuditLogs)
  - 01:40-02:05 two other users failed 50126 from the same IP (SigninLogs)
  - 02:31-02:35 sessions revoked, rogue method removed, account disabled (SOC)

WHAT WE THINK
  - Credential phishing campaign against Finance (confidence: medium, two Finance users targeted,
    user1 reported a "shared invoice" email on 2026-12-02 that was not quarantined)
  - Possible inbox rule creation between 01:52 and 02:31 (confidence: low, not yet checked)

SCOPE SO FAR
  Users: user1 (compromised), user2, user3 (attempted)   Hosts: none   Cloud: tenant <tenant-id>
  Data: user1 mailbox, payment approval workflow

ACTIONS ALREADY TAKEN
  - 02:31 sessions revoked   02:33 MFA method removed   02:35 account disabled

NOT YET DONE
  - Inbox rules and sent items review   - Search for the phishing email across mailboxes
  - User contact by phone (directory number) to confirm

ATTACHMENTS
  Triage record: <case-link>/SOC-2026-11873    Evidence folder: <evidence-store>/SOC-2026-11873
```

## Done when

- [ ] The ask is in the first three lines
- [ ] Facts carry a source and UTC time; inferences carry a confidence level
- [ ] Actions taken and not taken are both listed
- [ ] Triage record and evidence links work for the responder's account
- [ ] On-call was paged, and acknowledgement time is recorded in the case
