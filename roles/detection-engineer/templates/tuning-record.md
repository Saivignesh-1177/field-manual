---
title: Detection tuning record
role: detection-engineer
type: template
version: 1.0
owner: <detection-engineering-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Detection tuning record

A short record of every change that alters what a rule alerts on, so nobody quietly opens a blind spot while cutting noise.

Use when: adding an exclusion, changing a threshold or lookback, changing severity, or disabling a rule.

> How to use: attach to the PR that changes the rule. Fill "before" numbers from the last 30 days. Fill "after" numbers by replaying the new logic over the same 30 days before merge, then confirm in production after 14 days.

## Template

### 1. Request

| Field | Value |
|---|---|
| Tuning ID | TUN-<yyyy>-<nnn> |
| Rule ID and name | <id, name> |
| Requested by | <role / queue> |
| Reason | high FP rate / alert volume / missed detection / schema change / platform change |
| Evidence | <incident numbers or query showing the pattern> |

### 2. Before

| Measure (last 30 days) | Value |
|---|---|
| Alerts | <n> |
| True positive | <n> |
| Benign true positive | <n> |
| False positive | <n> |
| FP rate | <n%> |
| Analyst time spent (est.) | <hours> |

### 3. Change

| Field | Value |
|---|---|
| Type | exclusion / threshold / lookback / logic / severity / disable |
| Exact change | <diff or description> |
| Exclusion scope | <exact field = value combination> |
| Exclusion expiry | <yyyy-mm-dd> |
| Why this does not hide attacks | <reasoning: what an attacker would need to control to hit the exclusion> |
| Compensating control (if coverage reduced) | <rule ID, hunt, or accepted gap> |

### 4. After (replay over same 30 days)

| Measure | Value |
|---|---|
| Alerts | <n> |
| True positives still caught | <n of n> |
| FP rate | <n%> |

> If any historical true positive no longer fires, stop. Either redesign or record an accepted risk signed by the SOC lead.

### 5. Production check (14 days after merge)

| Measure | Value |
|---|---|
| Alerts | <n> |
| FP rate | <n%> |
| Issues seen | <none / description> |

### 6. Approvals

| Role | Decision | Date |
|---|---|---|
| Detection engineer (author) | | |
| Detection engineer (reviewer) | | |
| SOC lead (required for disable or coverage reduction) | | |

## Worked example

### 1. Request

| Field | Value |
|---|---|
| Tuning ID | TUN-2026-087 |
| Rule ID and name | DET-EP-0002, Encoded PowerShell execution |
| Requested by | SOC Tier 1 queue |
| Reason | High FP rate |
| Evidence | 212 alerts in 30 days, 198 from the same software deployment agent parent |

### 2. Before

| Measure | Value |
|---|---|
| Alerts | 212 |
| True positive | 1 |
| Benign true positive | 11 (admins running encoded scripts) |
| False positive | 200 |
| FP rate | 94% |
| Analyst time | about 35 hours |

### 3. Change

| Field | Value |
|---|---|
| Type | Exclusion |
| Exact change | Exclude when the parent is `deployagent.exe`, runs from `c:\program files\exampledeploy\agent\`, and has an approved SHA256 (query below) |
| Exclusion scope | Parent path AND parent file name AND SHA256 of parent in the approved list (3 hashes, current agent versions) |
| Exclusion expiry | 2027-03-31 (agent upgrade cycle) |
| Why this does not hide attacks | Attacker would need to execute through the signed deployment agent binary at that exact path with a known hash. That path is protected by application control. Deployment server compromise is covered by DET-EP-0031. |
| Compensating control | DET-EP-0031 (deployment server pushes package outside change window) |

Hash pinning was chosen over signer checks because the agent version is pinned and a hash cannot be reused by another binary signed with the same certificate.

```kql
let approved_hashes = dynamic(["<sha256-1>", "<sha256-2>", "<sha256-3>"]);
DeviceProcessEvents
| where FileName in~ ("powershell.exe", "pwsh.exe")
| where ProcessCommandLine matches regex @"(?i)\s[-/]e(c|n\w*)?\s"
| where not (InitiatingProcessFileName =~ "deployagent.exe"
             and InitiatingProcessFolderPath startswith @"c:\program files\exampledeploy\agent\"
             and InitiatingProcessSHA256 in (approved_hashes))
```

### 4. After (replay)

| Measure | Value |
|---|---|
| Alerts | 13 |
| True positives still caught | 1 of 1 (IR-2026-044, launched from winword.exe) |
| FP rate | 8% (1 of 13; the 11 admin cases are benign true positives and stay) |

### 5. Production check (14 days)

| Measure | Value |
|---|---|
| Alerts | 6 |
| FP rate | 0% |
| Issues | None. Agent v8.2 rollout planned for February: add its hash before then. |

### 6. Approvals

| Role | Decision | Date |
|---|---|---|
| Detection engineer (author) | Proposed | 2026-11-20 |
| Detection engineer (reviewer) | Approved | 2026-11-21 |
| SOC lead | Informed (no coverage reduction) | 2026-11-21 |

## Done when

- [ ] Before numbers come from the last 30 days, not memory
- [ ] Exclusion uses the narrowest field combination available and has an expiry
- [ ] Replay shows every historical true positive still fires, or an accepted risk is signed
- [ ] Compensating control named if coverage is reduced
- [ ] Rule spec section 7 updated
- [ ] 14-day production check recorded
- [ ] Expiry date has a calendar reminder or ticket
