---
title: Incident Timeline
role: incident-responder
type: template
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Incident Timeline

A single ordered list of what the attacker did and what responders did, each fact tied to a source.

Use when: any incident Sev 3 or higher, from the moment it is declared. It feeds MTTD, MTTC and MTTR, the executive updates and the lessons learned.

> Two tracks in one table: attacker activity (A) and response activity (R). Record UTC only. Every attacker row needs a source (log, evidence item ID). Mark confidence: Confirmed (seen in logs), Likely (strong inference), Possible (hypothesis to test). Add rows as you learn, then sort. Never delete a row; strike it through and note why if it turns out wrong.

## Template

**Case ID:** <case-id> | **Severity:** <current> | **IC:** <role> | **Scribe:** <role>

### Key timestamps

| Milestone | UTC | Source |
|---|---|---|
| First malicious activity | | |
| Detected (first alert or report) | | |
| Escalated to IR | | |
| Incident declared | | |
| Contained | | |
| Eradicated | | |
| Recovered | | |
| Closed | | |

### Timeline

| UTC | Track | Event | Actor / system | Source (log or evidence ID) | ATT&CK | Confidence |
|---|---|---|---|---|---|---|
| | A or R | | | | | |

### Decision log

| UTC | Decision | Made by (role) | Rationale | Alternatives considered |
|---|---|---|---|---|
| | | | | |

## Worked example

**Case ID:** IR-2026-0412 | **Severity:** Sev 2 | **IC:** IR on-call | **Scribe:** SOC shift lead

| Milestone | UTC | Source |
|---|---|---|
| First malicious activity | 2026-12-02 22:47 | E-002 CloudTrail |
| Detected | 2026-12-03 13:31 | GuardDuty finding |
| Escalated to IR | 2026-12-03 13:44 | SOC ticket |
| Declared | 2026-12-03 13:55 | Channel |
| Contained | 2026-12-03 14:41 | E-002 CloudTrail (deny policy attach) |
| Eradicated | 2026-12-04 11:20 | Change record |
| Recovered | 2026-12-04 16:00 | Pipeline green on new role |
| Closed | 2026-12-11 10:00 | Lessons learned held |

| UTC | Track | Event | Actor / system | Source | ATT&CK | Confidence |
|---|---|---|---|---|---|---|
| 2026-12-01 09:10 | A | Access key for `ci-deployer` committed to public fork of internal repo | GitHub | Secret scanning alert 17 | T1552.001 | Confirmed |
| 2026-12-02 22:47 | A | `GetCallerIdentity` from 203.0.113.50 using the key | AWS 111122223333 | E-002 | T1078.004 | Confirmed |
| 2026-12-02 22:52 | A | `CreateUser` `svc-backup2` and `CreateAccessKey` for it | AWS 111122223333 | E-002 | T1136.003, T1098.001 | Confirmed |
| 2026-12-02 23:05 | A | `RunInstances` x8, GPU instance types, us-east-1 | AWS 111122223333 | E-002 | T1496 | Confirmed |
| 2026-12-03 13:31 | R | GuardDuty finding on unusual instance launch | GuardDuty | Finding ID in ticket | | Confirmed |
| 2026-12-03 14:05 | R | Snapshots of 8 instances started | IR investigator | E-001 series | | Confirmed |
| 2026-12-03 14:41 | R | AWSDenyAll attached to `ci-deployer` and `svc-backup2`, both keys set Inactive | IR investigator | E-002 | | Confirmed |
| 2026-12-03 15:10 | A | No further API calls from 203.0.113.50 after containment | AWS 111122223333 | CloudTrail follow-up export E-005 | | Confirmed |

| UTC | Decision | Made by | Rationale | Alternatives |
|---|---|---|---|---|
| 2026-12-03 14:00 | Snapshot before terminating instances | IC | Need disk evidence of payload for scoping | Terminate immediately to stop cost; rejected, cost delta under one hour is small |
| 2026-12-03 14:38 | Deny-all on user rather than delete | IC | Reversible, keeps principal for log correlation | Delete user; rejected |

## Done when

- [ ] All key timestamps filled with a source
- [ ] Every attacker row has a source and a confidence level
- [ ] ATT&CK IDs checked against attack.mitre.org
- [ ] Every containment and recovery decision is in the decision log with rationale
- [ ] Possible and Likely rows either confirmed, disproved or listed as open questions in the report
- [ ] MTTD, MTTC and MTTR computed from this timeline and recorded in metrics
