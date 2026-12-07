---
title: Detection coverage map
role: detection-engineer
type: template
version: 1.0
owner: <detection-engineering-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Detection coverage map

A tested, honest view of which priority ATT&CK techniques the organisation can detect, which it only logs, and which it cannot see.

Use when: planning the detection backlog, reporting to leadership, answering an auditor about SI-4 monitoring, or after a threat profile changes.

> How to use: build the map against a threat profile (the adversaries and techniques that matter to your organisation), not the whole ATT&CK matrix. Refresh monthly. A technique counts as "Detected" only if a rule for it passed a test in this environment in the last 90 days. You can export the table to an ATT&CK Navigator layer for a visual, but keep this table as the source of truth.

## Coverage levels

| Level | Meaning | Counts toward coverage % |
|---|---|---|
| 4 Detected (tested) | Enabled rule, test passed in last 90 days, triage runbook exists | Yes |
| 3 Detected (untested) | Enabled rule, no recent test | No |
| 2 Hunt only | Telemetry present, scheduled hunting query, no alert | No |
| 1 Logged only | Telemetry present and retained, no content | No |
| 0 Blind | Required telemetry missing | No |
| N/A Not applicable | Technique cannot apply (platform not in use). Reason required | Excluded from denominator |

## Template

### Header

| Field | Value |
|---|---|
| Map version | <yyyy-mm> |
| Threat profile | <name and link, e.g. "Cloud-first SaaS, financially motivated actors, profile v3"> |
| Techniques in profile | <n> |
| Coverage % (level 4 / applicable) | <n%> |
| Prior month coverage % | <n%> |
| Prepared by | <role> |
| Reviewed by | <role> |

### Coverage table

| Tactic | Technique ID | Technique | Zone | Telemetry (tables) | Rules | Level | Last test | Gap / next action | Backlog ticket |
|---|---|---|---|---|---|---|---|---|---|
| <tactic> | <Tnnnn.nnn> | <name> | <zone> | <tables> | <rule IDs> | <0 to 4> | <date> | <action> | <ticket> |

### Summary by zone

| Zone | Techniques | Level 4 | Level 3 | Level 2 | Level 1 | Level 0 |
|---|---|---|---|---|---|---|
| <zone> | <n> | <n> | <n> | <n> | <n> | <n> |

### Top gaps (ranked)

> Rank by: likelihood in threat profile x impact x effort to close. Name the blocker (telemetry, licence, skills, platform team).

| Rank | Technique | Current level | Blocker | Plan | Target date |
|---|---|---|---|---|---|
| 1 | <id> | <level> | <blocker> | <plan> | <date> |

## Worked example

### Header

| Field | Value |
|---|---|
| Map version | 2026-12 |
| Threat profile | ExampleCo cloud SaaS profile v3 (credential theft, cloud control plane abuse, ransomware on corporate endpoints) |
| Techniques in profile | 14 (excerpt shown) |
| Coverage % | 6 of 13 applicable = 46% |
| Prior month coverage % | 38% |
| Prepared by | Detection Engineering |
| Reviewed by | SOC lead, Incident Response lead |

### Coverage table (excerpt)

| Tactic | Technique ID | Technique | Zone | Telemetry | Rules | Level | Last test | Gap / next action | Ticket |
|---|---|---|---|---|---|---|---|---|---|
| Initial Access | T1078.004 | Valid Accounts: Cloud Accounts | Identity | SigninLogs, CloudTrail | DET-ID-0011 | 4 | 2026-11-12 | None | |
| Credential Access | T1621 | MFA Request Generation | Identity | SigninLogs | DET-ID-0042, DET-ID-0043 | 4 | 2026-11-30 | None | |
| Credential Access | T1110.003 | Password Spraying | Identity | SigninLogs | DET-ID-0005 | 4 | 2026-10-20 | None | |
| Credential Access | T1528 | Steal Application Access Token | Identity | AuditLogs | DET-ID-0019 | 3 | never | Write consent phishing test | DE-311 |
| Persistence | T1098.001 | Additional Cloud Credentials | Identity | AuditLogs, CloudTrail | DET-ID-0021 (Entra only) | 3 | 2026-06-01 | Add AWS CreateAccessKey rule; retest | DE-312 |
| Privilege Escalation | T1098.003 | Additional Cloud Roles | Identity | AuditLogs, AzureActivity, CloudTrail | DET-CP-0003 | 4 | 2026-11-05 | None | |
| Defense Evasion | T1562.008 | Disable or Modify Cloud Logs | Detection & Response | AzureActivity, CloudTrail | DET-CP-0007 | 4 | 2026-11-05 | None | |
| Discovery | T1580 | Cloud Infrastructure Discovery | Workload | CloudTrail | none | 2 | n/a | Hunt weekly; alerting too noisy at current baseline | DE-320 |
| Collection | T1530 | Data from Cloud Storage | Data | CloudTrail data events (prod buckets only) | none | 1 | n/a | Need S3 data events on 3 more buckets (platform team) | PLAT-88 |
| Execution | T1059.001 | PowerShell | Workload | DeviceProcessEvents | DET-EP-0002 | 4 | 2026-11-18 | None | |
| Impact | T1490 | Inhibit System Recovery | Workload | DeviceProcessEvents | DET-EP-0009 | 3 | 2026-05-02 | Retest after EDR upgrade | DE-318 |
| Impact | T1486 | Data Encrypted for Impact | Workload | DeviceFileEvents | vendor rule | 3 | never | Write spec, adopt vendor rule formally, test with safe simulator | DE-319 |
| Exfiltration | T1567.002 | Exfiltration to Cloud Storage | Network | proxy logs (not onboarded) | none | 0 | n/a | Onboard proxy logs | LSO-014 |
| Execution | T1609 | Container Administration Command | Workload | none | none | N/A | n/a | No Kubernetes in profile scope this year | |

### Summary by zone

| Zone | Techniques | L4 | L3 | L2 | L1 | L0 |
|---|---|---|---|---|---|---|
| Identity | 6 | 4 | 2 | 0 | 0 | 0 |
| Detection & Response | 1 | 1 | 0 | 0 | 0 | 0 |
| Workload | 4 | 1 | 2 | 1 | 0 | 0 |
| Data | 1 | 0 | 0 | 0 | 1 | 0 |
| Network | 1 | 0 | 0 | 0 | 0 | 1 |

Note: the Identity row counts T1078.004, T1621, T1110.003, T1098.003 at level 4; T1562.008 is in Detection & Response. Total level 4 = 6 of 13 applicable.

### Top gaps

| Rank | Technique | Level | Blocker | Plan | Target |
|---|---|---|---|---|---|
| 1 | T1486 | 3 | No spec or test for vendor rule | Spec and simulator test | 2026-12-20 |
| 2 | T1567.002 | 0 | Proxy logs not onboarded | LSO-014 with network team | 2027-01-31 |
| 3 | T1530 | 1 | Data events missing on 3 buckets; cost concern | Platform team to enable with selectors on sensitive prefixes | 2027-01-15 |
| 4 | T1098.001 | 3 | AWS side missing | Write rule, retest both clouds | 2026-12-15 |

## Done when

- [ ] Threat profile named and linked; every technique in it appears in the table
- [ ] Every level 4 entry has a test date within 90 days
- [ ] Every N/A has a written reason
- [ ] Coverage % recomputed and compared to last month
- [ ] Top gaps ranked with a named blocker and backlog ticket
- [ ] Reviewed by SOC and IR leads
- [ ] Published where leadership and auditors can find it
