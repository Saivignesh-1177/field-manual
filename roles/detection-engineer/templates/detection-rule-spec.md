---
title: Detection rule specification
role: detection-engineer
type: template
version: 1.0
owner: <detection-engineering-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Detection rule specification

One spec per detection, stored next to the rule in the repo, so anyone can see why the rule exists, what it should catch, and how to prove it still works.

Use when: writing a new detection, adopting a vendor rule, or reviewing a rule nobody remembers the reason for.

> How to use: copy this file to `detections/<platform>/<rule-id>/SPEC.md`. Fill every section. "N/A" is allowed only with a reason. A PR that adds a rule without a completed spec and passing tests should not be merged.

## Template

### 1. Identity

| Field | Value |
|---|---|
| Rule ID | <DET-zone-nnnn> |
| Name | <short, behaviour-based name, no product names unless needed> |
| Owner | <role or team, not a person> |
| Backup owner | <role or team> |
| Status | draft / testing / production / deprecated |
| Severity | informational / low / medium / high |
| Platform | <Sentinel analytics / Defender XDR custom detection / Splunk ES / other> |
| Zone | <Identity / Network / Data / Workload / Detection & Response / Governance / Delivery / AI Systems> |
| Created / last changed | <yyyy-mm-dd> / <yyyy-mm-dd> |

### 2. Why this rule exists

> One paragraph. What attacker behaviour, what source of the requirement (intel report, incident, gap in coverage map, audit finding), and what happens if we miss it.

### 3. ATT&CK mapping

| Tactic | Technique ID | Technique name | Confidence the rule detects it |
|---|---|---|---|
| <tactic> | <Tnnnn.nnn> | <name> | high / partial |

> Map to the most specific sub-technique you can justify. Do not map to techniques the rule only touches indirectly.

### 4. Data source

| Field | Value |
|---|---|
| Table / index / sourcetype | <e.g. SigninLogs> |
| Required fields | <list> |
| Source onboarding record | <link to log-source-onboarding record> |
| Expected latency | <p95 ingestion delay> |
| Retention needed for lookback | <days> |
| Known gaps | <hosts, accounts, regions, or event types not covered> |

### 5. Logic

> Plain-language description first, then the query. State the schedule, lookback, and threshold and why each value was chosen.

- Plain language: <what the rule looks for>
- Schedule / lookback: <run every N, look back M>
- Threshold: <value and reason>
- Suppression / grouping: <how alerts are grouped, how long duplicates are suppressed>

```
<query>
```

### 6. Entity mapping and alert content

| Entity | Field |
|---|---|
| Account | <field> |
| Host | <field> |
| IP | <field> |
| Cloud resource / app | <field> |

Alert title pattern: <e.g. "MFA denials for {UserPrincipalName} from {IPCount} IPs">
Triage runbook: <link>

### 7. False positive analysis

| Known benign cause | How common | Handling (enrich / exclude / accept) | Exclusion scope and expiry |
|---|---|---|---|
| <cause> | <per week> | <choice> | <exact field values, expiry date> |

Expected alert volume after tuning: <n per day/week>

### 8. False negative analysis (blind spots)

> What an attacker could do to perform the same technique without firing this rule. Name the companion rules or accepted gaps.

### 9. Test cases

| # | Type | Input (how produced) | Expected result | Last run | Result |
|---|---|---|---|---|---|
| 1 | Positive | <sample event file or emulation command> | Alert fires with correct entities | <date> | pass/fail |
| 2 | Negative | <benign look-alike> | No alert | <date> | pass/fail |
| 3 | Edge | <boundary: threshold minus one, different casing, etc.> | <expected> | <date> | pass/fail |

### 10. Response expectation

| Field | Value |
|---|---|
| Who receives it | <SOC queue / on-call> |
| Response SLA | <minutes/hours> |
| First three triage actions | <1, 2, 3> |
| Auto-response (if any) | <playbook name and what it does> |

### 11. Review and retirement

- Review cadence: <quarterly / semiannual>
- Retire if: <e.g. zero true positives in 12 months and technique covered by another tested rule>

## Worked example

### 1. Identity

| Field | Value |
|---|---|
| Rule ID | DET-ID-0042 |
| Name | MFA push denial burst for a single user |
| Owner | Detection Engineering |
| Backup owner | SOC Tier 2 |
| Status | production |
| Severity | medium (high if followed by a successful sign-in within 30 min) |
| Platform | Microsoft Sentinel scheduled analytics rule |
| Zone | Identity |
| Created / last changed | 2026-09-14 / 2026-11-30 |

### 2. Why this rule exists

ExampleCo incident IR-2026-031 began with an attacker holding a valid password who sent repeated MFA push prompts until the user approved one. No alert fired; the user reported it two days later. This rule closes that gap and supports the identity section of the coverage map.

### 3. ATT&CK mapping

| Tactic | Technique ID | Technique name | Confidence |
|---|---|---|---|
| Credential Access | T1621 | Multi-Factor Authentication Request Generation | high |
| Initial Access | T1078.004 | Valid Accounts: Cloud Accounts | partial (only the MFA stage) |

### 4. Data source

| Field | Value |
|---|---|
| Table | SigninLogs |
| Required fields | TimeGenerated, UserPrincipalName, ResultType, IPAddress, Location, AppDisplayName |
| Source onboarding record | LSO-007 Entra ID sign-in logs |
| Expected latency | p95 under 8 minutes |
| Retention needed | 1 day lookback, 90 days for investigation |
| Known gaps | Sign-ins to apps federated outside Entra ID; third-party MFA providers that do not write result 500121 |

### 5. Logic

- Plain language: five or more MFA denials for one user within 15 minutes.
- Schedule / lookback: every 10 min, lookback 20 min (overlap absorbs ingestion delay).
- Threshold: 5. Baseline over 60 days showed 99.5th percentile of legitimate denials per user per 15 min was 2.
- Suppression: one alert per user per 2 hours.

```kql
let threshold = 5;
SigninLogs
| where TimeGenerated > ago(20m)
| where ResultType == "500121"
| summarize Denials = count(), IPs = make_set(IPAddress, 10), Countries = make_set(tostring(LocationDetails.countryOrRegion), 10),
            FirstSeen = min(TimeGenerated), LastSeen = max(TimeGenerated) by UserPrincipalName
| where Denials >= threshold
| join kind=leftouter (
    SigninLogs
    | where TimeGenerated > ago(20m) and ResultType == "0"
    | summarize LastSuccess = max(TimeGenerated) by UserPrincipalName
  ) on UserPrincipalName
| extend SuccessAfterDenials = isnotnull(LastSuccess) and LastSuccess > FirstSeen
```

### 6. Entity mapping and alert content

| Entity | Field |
|---|---|
| Account | UserPrincipalName |
| IP | IPs (first element) |

Alert title: "MFA denial burst: {Denials} denials for {UserPrincipalName}"
Triage runbook: ../../soc-analyst/runbooks/mfa-fatigue.md

### 7. False positive analysis

| Known benign cause | How common | Handling | Scope and expiry |
|---|---|---|---|
| User with a broken authenticator app retrying | 1 to 2 per week | Accept; analyst checks for success from known device | None |
| Load test account in staging tenant | Daily before tuning | Exclude | UserPrincipalName == "svc-loadtest@contoso.example", expires 2027-03-31 |

Expected volume after tuning: 2 to 4 per week.

### 8. False negative analysis

- Attacker spaces prompts more than 15 minutes apart: covered partly by DET-ID-0043 (24 h count of denials above 10).
- User approves on the first or second prompt: not detected here; relies on DET-ID-0011 (sign-in from new country plus new device).
- Number matching reduces but does not remove this technique; social engineering by phone still works.

### 9. Test cases

| # | Type | Input | Expected | Last run | Result |
|---|---|---|---|---|---|
| 1 | Positive | Replay `tests/DET-ID-0042/positive.json` (6 events, result 500121, user user@contoso.example, IP 203.0.113.50) | 1 alert, Account entity user@contoso.example | 2026-11-30 | pass |
| 2 | Negative | `tests/DET-ID-0042/negative.json` (2 denials, then success) | No alert | 2026-11-30 | pass |
| 3 | Edge | Exactly 4 denials in 15 min | No alert | 2026-11-30 | pass |
| 4 | Live | Purple team: 6 pushes to test account from 198.51.100.20 | Alert within 20 min | 2026-10-02 | pass (alert at 13 min) |

### 10. Response expectation

| Field | Value |
|---|---|
| Who receives it | SOC queue |
| Response SLA | 30 min; 15 min if SuccessAfterDenials is true |
| First three triage actions | Contact user on a known channel; check for successful sign-in and new MFA method registration; revoke sessions if user did not initiate |
| Auto-response | Playbook adds the user to the "Require reauthentication" group; no account disable |

### 11. Review and retirement

- Review: quarterly with the identity rules batch.
- Retire if: phishing-resistant MFA (FIDO2 or certificate) is enforced for all users and push is disabled tenant-wide.

## Done when

- [ ] Every section filled; any "N/A" has a reason
- [ ] ATT&CK IDs checked against attack.mitre.org (current version)
- [ ] Data source has an onboarding record and known gaps listed
- [ ] Threshold justified by a baseline, not a guess
- [ ] At least one positive, one negative, and one edge test pass in CI
- [ ] Entity mapping set so incidents group correctly
- [ ] Triage runbook linked and the SOC has seen it
- [ ] Every exclusion has scope and expiry date
- [ ] Coverage map updated with this rule
- [ ] PR reviewed by a second detection engineer
