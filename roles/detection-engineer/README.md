---
title: Detection Engineer handbook
role: detection-engineer
type: handbook
version: 1.0
owner: <detection-engineering-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Detection Engineer handbook

What a detection engineer owns, how the work is paced and measured, and where it hands off to neighbouring roles.

Use when: you are starting in the role, hiring for it, setting team goals, or settling a "whose job is this" argument.

## What the role owns

The detection engineer turns threat knowledge into alerts that fire on real attacker behaviour, reach a human with enough context to act, and stay healthy over time. Detections are treated as code: written to a spec, version controlled, tested, reviewed, deployed through a pipeline, measured, and retired when they stop earning their keep.

Owned outcomes:

1. **Telemetry fitness.** The log sources that the threat model depends on are onboarded, parsed, retained, and monitored for silence.
2. **Detection content.** Rules, analytics, and hunting queries mapped to MITRE ATT&CK, each with a spec, test cases, and a named owner.
3. **Coverage truth.** A coverage map that says what is detected, what is only logged, and what is blind, with evidence rather than hope.
4. **Signal quality.** False positive rate and alert volume kept at a level the SOC can actually work.
5. **Detection pipeline.** Repo, CI checks, deployment to SIEM/XDR, and rollback.

Not owned (but influenced): triage of individual alerts (SOC analyst), incident command (incident responder), patching (vulnerability management), logging configuration on the source platform itself (platform or cloud team, with detection engineering as the requirements owner).

## Zone-by-zone responsibilities

| Zone | Telemetry the engineer must have | Detection focus | Typical artefacts |
|---|---|---|---|
| Identity | Entra ID SigninLogs, AADNonInteractiveUserSignInLogs, AuditLogs, AADServicePrincipalSignInLogs; AWS CloudTrail (ConsoleLogin, AssumeRole, IAM API); IdP logs | Credential abuse (T1078.004), MFA fatigue (T1621), consent phishing (T1528), new credentials on apps (T1098.001), role grants (T1098.003) | Sign-in anomaly rules, privileged role change rules, OAuth consent rules |
| Network | VPC Flow Logs, Azure VNet flow logs, firewall and proxy logs, DNS resolver query logs | C2 beaconing (T1071), exfiltration over web services (T1567), DNS tunnelling (T1071.004) | Beacon scoring queries, egress anomaly baselines, DNS entropy hunts |
| Data | S3 data events, Azure Storage logs, OfficeActivity / CloudAppEvents, DLP events | Bulk download or sync (T1530), public exposure changes, sharing link sprawl | Mass download rules, bucket policy change rules, external sharing rules |
| Workload | DeviceProcessEvents, DeviceNetworkEvents, DeviceFileEvents, Linux auditd or eBPF sensor, Kubernetes audit logs, Lambda/Functions logs | Execution (T1059), persistence, container escape (T1611), crypto mining (T1496), exec into pods (T1609) | EDR custom detections, K8s audit rules, runtime sensor rules |
| Detection & Response | SIEM health tables, connector status, alert and incident tables | Pipeline health, rule failures, ingestion delay, silent sources | Health workbooks, silent-source alerts, rule CI pipeline |
| Governance | Rule repo history, coverage map, tuning records | Evidence that controls operate (NIST SP 800-53 SI-4, AU-6, AU-12; ISO 27001 A.8.16) | Coverage reports, quarterly rule review, audit evidence packs |
| Delivery | GitHub/GitLab audit logs, CI runner logs, Terraform plan/apply logs, artifact registry events | Pipeline tampering, secret exposure, unexpected IaC drift, branch protection removal | Rules on repo admin changes, workflow file changes, token creation |
| AI Systems | Model gateway logs, prompt/response audit logs, Azure OpenAI / Bedrock invocation logs, agent tool-call logs | Prompt injection leading to tool misuse, unusual model access, bulk data via model APIs (map to MITRE ATLAS where ATT&CK has no fit) | Gateway anomaly rules, agent tool-call allowlist violations |

## Cadence calendar

| Cadence | Activity | Output |
|---|---|---|
| Daily | Check detection health view: failed rules, ingestion delay, silent sources | Tickets for any red item |
| Daily | Read SOC feedback queue (false positive and missed detection tags) | Tuning backlog items |
| Weekly | Ship detections through the pipeline (target 2 to 5 merged changes) | Merged PRs with tests |
| Weekly | Review top 10 noisiest rules by alert count | Tuning records |
| Weekly | Threat intel intake triage with CTI or SOC lead | Prioritised detection backlog |
| Monthly | Coverage map refresh against top threat profiles | Updated coverage map, gap list |
| Monthly | Purple team or atomic test run against a sample of rules | Pass/fail per rule, fix tickets |
| Quarterly | Rule review: every rule older than 12 months or with zero true positives is re-justified or retired | Retirement list, owner confirmations |
| Quarterly | Log source cost and retention review with platform team | Retention and tiering decisions |
| Annual | Threat model refresh and detection strategy reset | Strategy doc, next year's coverage targets |
| Annual | Tabletop of "SIEM is down" and "major source lost" scenarios | Fallback procedure updates |

## First 30 / 60 / 90 days

| Window | Goals | Evidence of done |
|---|---|---|
| Days 1 to 30 | Get read access to SIEM, EDR, cloud logs, rule repo. Inventory every log source with last-seen time. Inventory every enabled rule with owner, ATT&CK ID, 30-day alert count, true positive count. Sit two SOC shifts. | Source inventory and rule inventory in the repo. List of the 10 noisiest rules and 5 silent sources. |
| Days 31 to 60 | Stand up or fix the detection-as-code pipeline (lint, query validation, unit tests with sample events, PR review). Tune the 5 noisiest rules. Add silent-source monitoring for tier 1 sources. | Pipeline running on every PR. Tuning records filed. Silent-source alerts live. |
| Days 61 to 90 | Build the first coverage map against an agreed threat profile. Ship 5 to 10 new detections for the top gaps, each with spec and test. Agree metrics and targets with the SOC lead. | Coverage map v1 published. New rules in production with test evidence. Metrics dashboard live. |

## How the role is measured

Target ranges are suggested defaults, tune to your environment.

| Metric | Formula | Target range | Notes |
|---|---|---|---|
| Mean time to detect (MTTD) | sum(alert_time - first_malicious_event_time) / count(true positive incidents) | Under 15 min for tier 1 techniques; under 24 h overall | Needs incident timelines from IR to compute honestly |
| Detection coverage (priority techniques) | techniques with at least one tested, enabled rule / techniques in the agreed threat profile x 100 | 60 to 80% in year one; above 85% mature | Count only rules that passed a test in the last 90 days |
| Log source health | tier 1 sources with data in the last expected interval / total tier 1 sources x 100 | 99% or higher | Measured hourly, reported weekly |
| False positive rate | alerts closed as false positive / total alerts closed x 100, per rule and overall | Under 30% overall; any single rule above 80% is a tuning candidate | Benign true positives tracked separately from false positives |
| Alert-to-incident ratio | alerts / incidents opened | Trend down quarter on quarter | Rising ratio means noise is outpacing signal |
| Detection lead time | date rule deployed - date intel or gap was accepted into backlog | Under 5 business days for priority items | From the backlog ticket, not the PR |
| Rule test pass rate | rules passing last test run / rules tested x 100 | 95% or higher | Failed tests are bugs, not noise |
| Detections found by detection | incidents first raised by an owned rule / all confirmed incidents x 100 | Above 70% | The rest came from users, third parties, or luck |
| Tuning cycle time | tuning record closed - tuning request opened | Under 10 business days | Measures responsiveness to SOC feedback |
| Ingestion delay (p95) | p95 of (ingestion_time() - TimeGenerated) per source | Under 10 min for tier 1 | Delay directly adds to MTTD |

## RACI with neighbouring roles

R = responsible, A = accountable, C = consulted, I = informed.

| Activity | Detection engineer | SOC analyst | Incident responder | Threat intel | Cloud/platform team | Vuln management |
|---|---|---|---|---|---|---|
| Define logging requirements per source | A/R | C | C | C | R (implements) | I |
| Onboard and parse a new log source | R | I | I | I | A | I |
| Write and deploy a detection rule | A/R | C | C | C | I | I |
| Triage an individual alert | I | A/R | C | I | I | I |
| Tune a noisy rule | A/R | C (provides feedback) | I | I | I | I |
| Run an incident | C | R | A/R | C | C | C |
| Post-incident detection gap fix | A/R | C | C | I | C | I |
| Detection for actively exploited CVE | R | I | I | C | I | A (exposure data) |
| Coverage map and reporting | A/R | C | C | C | I | I |

## Common failure modes

| Failure mode | What it looks like | Fix |
|---|---|---|
| Rule count as success metric | 600 enabled rules, nobody can say what 40% of them catch | Measure coverage of priority techniques and true positive yield, not rule count |
| No tests | A schema change silently breaks a rule for months | Every rule ships with a positive and negative test event; CI runs them |
| Silent sources | Connector broke in March, found in an incident in September | Per-source heartbeat alerts with expected intervals |
| Tuning by deletion | Noisy rule disabled, technique now uncovered | Tuning record required; disabling needs a replacement or accepted gap |
| Exclusions too broad | Allowlist on a whole subnet or a service account used by attackers too | Exclusions scoped to the narrowest field combination, reviewed quarterly, expiry date set |
| Vendor rules on autopilot | Out-of-the-box analytics enabled with defaults nobody read | Each vendor rule gets an owner and a spec like any custom rule |
| Alerts without context | Analyst gets "suspicious sign-in" with no user, IP, or next step | Spec requires entity mapping, triage steps, and runbook link |
| Coverage map from documentation | Map says "covered" because the product claims it | Coverage counts only after a test fires the rule in this environment |

## Expectations by level

| Level | Scope | Expected behaviours | Interview signals |
|---|---|---|---|
| Junior | Single rules and sources, guided | Writes correct KQL/SPL/SQL from a spec, adds test events, files tuning records, notices broken sources | Can explain why a query returns too much; reads a raw log event and names the useful fields; asks what "normal" looks like before writing a threshold |
| Mid | A zone or platform end to end | Writes specs from intel without help, designs exclusions that do not open holes, owns pipeline checks, runs purple team tests, mentors on query performance | Talks about false negatives as readily as false positives; can map a technique to the specific log fields that prove it; has retired rules and can say why |
| Senior | Detection strategy for the organisation | Sets the threat profile and coverage targets, negotiates logging budgets, designs the detection-as-code platform, defines metrics with SOC and IR leads, decides what not to detect | Frames work in risk and cost terms; knows where telemetry is blind and says so; can describe a detection that failed in production and the system change that followed |

## Related pages

- Cheatsheet: [cheatsheet.md](cheatsheet.md)
- Templates: [detection rule spec](templates/detection-rule-spec.md), [coverage map](templates/detection-coverage-map.md), [log source onboarding](templates/log-source-onboarding.md), [tuning record](templates/tuning-record.md)
- Runbooks: [new detection from threat intel](runbooks/new-detection-from-threat-intel.md), [noisy rule tuning](runbooks/noisy-rule-tuning.md), [log source went silent](runbooks/log-source-silent.md)
- Neighbours: [SOC analyst](../soc-analyst/), [incident responder](../incident-responder/), [vulnerability management engineer](../vulnerability-management-engineer/)
- References: [MITRE ATT&CK](https://attack.mitre.org/), [MITRE ATLAS](https://atlas.mitre.org/), [Sigma specification](https://github.com/SigmaHQ/sigma-specification), [NIST SP 800-53 Rev 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
