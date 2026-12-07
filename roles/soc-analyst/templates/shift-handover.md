---
title: Shift Handover
role: soc-analyst
type: template
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Shift Handover

A standard end-of-shift note so no case, escalation or tool problem gets lost between shifts.

Use when: at the end of every shift, including quiet ones. Read it aloud on the handover call if there is one.

> Write it in the last 30 minutes of the shift. Every open case gets an owner and a next action with a time. The incoming analyst acknowledges in writing; until then the outgoing analyst still owns the queue.

## Template

```text
Shift: <date> <start-end UTC>     Outgoing: <handle>     Incoming: <handle>

1. Queue state
   Open: <n> (critical <n>, high <n>, medium <n>, low <n>)
   Oldest open high/critical: <case-id>, age <h:mm>
   SLA breaches this shift: <n> (<case-ids>)

2. Active escalations / incidents
   <esc-id / inc-id> | <one-line status> | IR owner: <handle> | next update due: <time>

3. Open cases needing action
   <case-id> | <summary> | next action | due (UTC) | new owner

4. Watch list (entities to keep an eye on)
   <entity> | why | until (UTC)

5. Tool and data health
   Connectors silent or delayed: <source, since when, ticket>
   Console or access issues: <issue>

6. Noisy rules this shift
   <rule-name> | <count> | tuning ticket <id or "to raise">

7. Temporary changes in place
   <suppression / block / isolation> | set by | expires (UTC)

Acknowledged by incoming: <handle> at <time UTC>
```

## Worked example

```text
Shift: 2026-12-03 00:00-08:00 UTC     Outgoing: soc-l1-02     Incoming: soc-l2-05

1. Queue state
   Open: 14 (critical 0, high 2, medium 7, low 5)
   Oldest open high: SOC-2026-11880, age 1:25
   SLA breaches this shift: 1 (SOC-2026-11861, medium, waited 4:10 behind ESC-2026-0419)

2. Active escalations
   ESC-2026-0419 | Finance phishing, user1 compromised, account disabled | IR owner: ir-oncall-1 | next update 09:00

3. Open cases needing action
   SOC-2026-11880 | Malware alert on FIN-LT-0231, quarantined by AV | confirm no persistence (runbook endpoint-malware-alert) | 09:30 | soc-l2-05
   SOC-2026-11884 | OAuth consent to "PDF Toolkit Pro" by user2 | check grant scope | 10:00 | soc-l2-05

4. Watch list
   203.0.113.0/24 | source of ESC-2026-0419 sign-ins | 2026-12-05 00:00
   user2@contoso.example | targeted by same IP, failed only | 2026-12-05 00:00

5. Tool and data health
   AWS CloudTrail connector delayed about 40 min since 05:10, ticket PLAT-7731
   No console issues

6. Noisy rules
   "Rare process on server" | 212 | DE-4410 raised (backup agent update)

7. Temporary changes
   Host isolation FIN-LT-0231 | soc-l1-02 | until released by IR or 2026-12-04 08:00

Acknowledged by incoming: soc-l2-05 at 07:58 UTC
```

## Done when

- [ ] Every open high or critical case has an owner and a due time
- [ ] Every active escalation lists the IR owner and next update time
- [ ] Every temporary suppression, block or isolation has an expiry
- [ ] Data source health is stated, even if "all green"
- [ ] Incoming analyst acknowledged with a time
