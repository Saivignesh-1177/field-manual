---
title: Log source onboarding record
role: detection-engineer
type: template
version: 1.0
owner: <detection-engineering-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Log source onboarding record

The single record for a log source: why it is collected, how it arrives, what it costs, how its health is watched, and which detections depend on it.

Use when: adding a new source to the SIEM, inheriting an undocumented source, or deciding whether a source can be cut to save cost.

> How to use: one record per source, stored as `log-sources/LSO-<nnn>.md`. The platform team usually does the collection work; the detection engineer owns this record and the requirements in it. A source is not "onboarded" until the health check is live and at least one detection or hunt uses it.

## Template

### 1. Summary

| Field | Value |
|---|---|
| Record ID | LSO-<nnn> |
| Source name | <product and log type> |
| Zone | <zone> |
| Tier | 1 (detection-critical, alert on silence within 1 h) / 2 (alert within 24 h) / 3 (investigation only) |
| Requirement owner | Detection Engineering |
| Collection owner | <platform / network / cloud team> |
| Status | requested / in progress / live / deprecated |
| Live date | <yyyy-mm-dd> |

### 2. Why we collect it

> Which threat profile techniques, incidents, or compliance controls need this data. If nothing needs it, do not collect it.

| Driver | Reference |
|---|---|
| ATT&CK techniques | <IDs> |
| Compliance | <e.g. NIST SP 800-53 AU-2, AU-12; PCI DSS v4.0 Req 10> |
| Investigations | <what IR needs it for> |

### 3. Collection path

| Field | Value |
|---|---|
| Origin | <service, account/subscription/tenant scope> |
| Method | <native connector / diagnostic setting / agent / API pull / syslog / S3 + queue> |
| Destination table / index | <name> |
| Scope covered | <all accounts? all regions? all subscriptions?> |
| Scope excluded and why | <list> |
| Config as code | <repo path for diagnostic settings, trail config, DCR, etc.> |

### 4. Schema and parsing

| Field we rely on | Source field | Normalised name (ASIM / CIM) | Notes |
|---|---|---|---|
| <time> | <field> | <name> | <timezone, format> |

Sample event: `tests/log-sources/LSO-<nnn>/sample.json`

### 5. Volume, cost, retention

| Field | Value |
|---|---|
| Expected daily volume | <GB/day> |
| Estimated monthly cost | <amount, tier> |
| Hot retention | <days> |
| Archive / long-term retention | <days, location> |
| Filtering at source | <what is dropped and why> |

### 6. Health monitoring

| Check | Expected value | Alert rule | Severity |
|---|---|---|---|
| Last event age | < <interval> | <rule ID> | <sev> |
| Daily volume vs 7-day median | within <x%> | <rule ID> | <sev> |
| p95 ingestion delay | < <minutes> | <rule ID> | <sev> |

### 7. Dependent content

| Rule / hunt / workbook | ID |
|---|---|
| <name> | <id> |

### 8. Validation

| Test | How | Date | Result |
|---|---|---|---|
| Events arrive | <generate an event, find it in SIEM> | <date> | <pass/fail> |
| All scope present | <query showing distinct accounts/subscriptions> | <date> | <pass/fail> |
| Parsing correct | <query showing required fields non-empty> | <date> | <pass/fail> |
| Health alert fires | <stop a test source or simulate> | <date> | <pass/fail> |

## Worked example

### 1. Summary

| Field | Value |
|---|---|
| Record ID | LSO-011 |
| Source name | AWS CloudTrail management events, organisation trail |
| Zone | Identity, Workload, Detection & Response |
| Tier | 1 |
| Requirement owner | Detection Engineering |
| Collection owner | Cloud Platform team |
| Status | live |
| Live date | 2026-08-04 |

### 2. Why we collect it

| Driver | Reference |
|---|---|
| ATT&CK techniques | T1078.004, T1098.001, T1098.003, T1562.008, T1580 |
| Compliance | NIST SP 800-53 AU-2, AU-12; CIS AWS Foundations section 3 (logging) |
| Investigations | Every AWS account compromise investigation starts here |

### 3. Collection path

| Field | Value |
|---|---|
| Origin | Organisation trail in management account, all 42 member accounts, all regions |
| Method | Trail to central S3 bucket in log archive account 111122223333; SIEM pulls via S3 notifications to SQS |
| Destination | Sentinel table AWSCloudTrail; Athena table for long lookback |
| Scope covered | Management events (read and write) for all accounts and regions |
| Scope excluded | Data events (separate record LSO-012, selected buckets only) |
| Config as code | `infra/logging/cloudtrail-org.tf` |

### 4. Schema and parsing

| Field we rely on | Source field | Sentinel column | Notes |
|---|---|---|---|
| Time | eventTime | TimeGenerated | UTC |
| Principal | userIdentity.arn | UserIdentityArn | Assumed-role ARNs include session name |
| Action | eventName | EventName | |
| Source IP | sourceIPAddress | SourceIpAddress | AWS service names appear here for service calls |
| Error | errorCode | ErrorCode | Empty on success |

### 5. Volume, cost, retention

| Field | Value |
|---|---|
| Expected daily volume | 6 to 9 GB/day |
| Hot retention | 90 days in Sentinel |
| Long-term | 400 days in S3 (Object Lock, governance mode), queried via Athena |
| Filtering at source | None for management events |

### 6. Health monitoring

| Check | Expected | Alert rule | Severity |
|---|---|---|---|
| Last event age | under 30 min | DET-DR-0001 | high |
| Distinct accounts per day | 42 | DET-DR-0004 | medium |
| Daily volume vs 7-day median | within 50% | DET-DR-0002 | medium |
| p95 ingestion delay | under 15 min | DET-DR-0003 | low |

### 7. Dependent content

| Content | ID |
|---|---|
| Root user activity | DET-CP-0001 |
| Logging tampering | DET-CP-0007 |
| IAM credential creation | DET-CP-0010 |
| Weekly discovery hunt | HUNT-CP-0002 |

### 8. Validation

| Test | How | Date | Result |
|---|---|---|---|
| Events arrive | `aws sts get-caller-identity` from a test role, found in AWSCloudTrail within 12 min | 2026-08-04 | pass |
| All scope present | `AWSCloudTrail \| where TimeGenerated > ago(1d) \| summarize dcount(RecipientAccountId)` returned 42 | 2026-08-04 | pass |
| Parsing correct | EventName, UserIdentityArn, SourceIpAddress non-empty on 100% of a 10k sample | 2026-08-04 | pass |
| Health alert fires | Paused SQS consumer in staging for 45 min | 2026-08-05 | pass |

## Done when

- [ ] Drivers listed; source is needed by at least one technique, control, or investigation
- [ ] Full scope confirmed with a query (accounts, subscriptions, regions, hosts)
- [ ] Required fields parse and are non-empty in a sample
- [ ] Retention meets investigation and compliance needs
- [ ] Silence, volume, and delay checks live and tested
- [ ] Dependent content listed
- [ ] Collection config stored as code
- [ ] Coverage map updated (levels move from 0 to 1 or higher)
