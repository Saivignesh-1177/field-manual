---
title: SOC Analyst Handbook
role: soc-analyst
type: handbook
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# SOC Analyst Handbook

What a SOC analyst owns, how the work runs day to day, and how good work is measured.

Use when: you are joining a SOC, building one, writing a job description, or checking whether your queue habits hold up.

## What the role owns

The SOC analyst owns the alert from the moment it lands in the queue until it is either closed with a defensible reason or handed to incident response with enough context that nobody has to redo the triage.

| Owns | Does not own (hands off to) |
|---|---|
| Alert intake, triage, enrichment, verdict | Writing or retiring detection logic (detection engineer) |
| First containment actions inside the pre-approved list (revoke sessions, isolate host, disable user) | Declaring an incident, running the incident bridge (incident responder) |
| Case notes good enough to be evidence | Patching, remediation of root cause (platform or vuln management) |
| Tuning feedback with data attached | Policy exceptions, risk acceptance (governance) |
| Shift handover | Customer or regulator communication (incident lead, legal) |

Pre-approved containment list (agree this in writing with the incident response lead and keep it in the SOC wiki): revoke user sessions, reset password with forced MFA re-registration, disable a user, isolate a managed endpoint, block a file hash or sender, revoke an OAuth grant for a single user, deactivate an IAM access key. Anything else needs the on-call incident responder.

## Zone-by-zone responsibilities

| Zone | What the analyst does | Typical alerts | Primary data |
|---|---|---|---|
| Identity | Triage risky sign-ins, MFA abuse, consent grants, privileged role changes; revoke sessions | Impossible travel, MFA fatigue, risky user, new role assignment | SigninLogs, AADNonInteractiveUserSignInLogs, AuditLogs, IdentityLogonEvents, CloudTrail (ConsoleLogin, AssumeRole) |
| Network | Validate C2 or scan alerts against host context; block indicators via approved list | Beaconing, connection to known-bad IP, port scan from inside | DeviceNetworkEvents, firewall logs, VPC Flow Logs, DNS logs |
| Data | Confirm or dismiss mass download, external share, sensitive label removal | Mass file download, anonymous link creation, DLP match | OfficeActivity, CloudAppEvents, S3 data events, storage diagnostics |
| Workload | Triage endpoint and server malware, suspicious process trees, container runtime alerts; isolate hosts | Malware detected, suspicious PowerShell, crypto miner, container drift | DeviceProcessEvents, DeviceFileEvents, AlertEvidence, GuardDuty, Defender for Cloud |
| Detection & Response | Work the queue, write case notes, feed tuning requests, run runbooks, escalate | All of the above | SecurityIncident, SecurityAlert, AlertInfo, case tool |
| Governance | Keep case records complete enough for audit; follow evidence handling rules; report SLA numbers | Audit sampling requests | Case tool exports, this handbook's templates |
| Delivery | Triage alerts on CI/CD identities and secrets; hand findings to platform team | Leaked secret alert, pipeline identity used from new IP, unusual IaC change in prod | GitHub audit log, CloudTrail, AzureActivity |
| AI Systems | Triage alerts on AI app consent, prompt-injection or data exfil signals from AI tools, and abuse of AI service keys | New OAuth consent to AI app, spike in model API key use, sensitive data in AI app traffic | CloudAppEvents, AuditLogs, cloud AI service logs |

## Cadence

| When | What | Output |
|---|---|---|
| Every shift start | Read the handover, check queue age, check connector health dashboard | Acknowledged handover |
| Every shift | Work queue by severity then age; update every open case at least once | Case notes |
| Every shift end | Write handover ([template](templates/shift-handover.md)) | Handover note |
| Daily | 15-minute stand-up: open escalations, noisy rules, anything weird | Tuning tickets |
| Weekly | Review top 10 noisiest rules with detection engineering; peer review 5 random closed cases | Tuning backlog, QA scores |
| Monthly | SLA and FP report; refresh the pre-approved action list; one tabletop drill on a runbook | Metrics pack |
| Quarterly | Runbook review (each runbook re-tested against a live or simulated case); purple-team exercise with detection engineering | Updated runbooks |
| Annual | Re-validate access to every console; retest escalation contacts; role and skill review | Access attestation |

## First 30 / 60 / 90 days

| Window | Goals | Proof |
|---|---|---|
| Days 1-30 | Get access to SIEM, EDR, identity console, case tool, cloud read roles. Shadow 10 shifts. Run every runbook in this folder against a test or historical case. Learn the top 20 alert rules by volume. | Can triage the top 5 alert types solo with peer review |
| Days 31-60 | Own a queue slice. Write case notes that pass QA without edits. Submit 3 tuning requests with data. Take part in one real escalation end to end. | QA score at or above team median; tuning tickets accepted |
| Days 61-90 | Run a shift as primary. Propose one runbook improvement. Build one saved hunting query that the team adopts. | Primary on-call without shadow; merged runbook change |

## Metrics

Target ranges are suggested defaults, tune to your environment.

| Metric | Formula | Target range | Notes |
|---|---|---|---|
| MTTA (mean time to acknowledge) | sum(first_analyst_action_time - alert_created_time) / count(alerts) | High: under 15 min; Medium: under 1 h | Measure per severity. A ticket auto-assigned does not count as acknowledged |
| MTTD (mean time to detect) | sum(alert_created_time - first_malicious_event_time) / count(true_positive_cases) | Under 1 h for identity and endpoint; under 24 h overall | Only for confirmed true positives; first event time comes from the investigation |
| MTTR (mean time to respond, triage to containment) | sum(containment_time - alert_created_time) / count(true_positive_cases) | High: under 4 h | Containment means the first action from the pre-approved list, not full recovery |
| False-positive rate | count(closed_as_false_positive) / count(closed_alerts) x 100 | Under 30% per rule; trend down | Report per rule. Benign true positives (real but expected activity) are counted separately |
| SLA compliance | count(alerts_triaged_within_sla) / count(alerts) x 100 | 95% or higher | SLA per severity defined in the SOC standard |
| Escalation accuracy | count(escalations_confirmed_as_incident_or_needing_IR) / count(escalations) x 100 | 60 to 90% | Below 60%: over-escalation. Above 90%: probably under-escalating borderline cases |
| Reopen rate | count(cases_reopened_within_30d) / count(closed_cases) x 100 | Under 3% | Reopen means the closure verdict was wrong or incomplete |
| Case QA score | sum(qa_score) / count(sampled_cases) | 85% or higher | Score against the closure template checklist |
| Queue age | max(now - alert_created_time) for open alerts at shift end | No high older than 4 h | Watch the tail, not the mean |

## RACI with neighbouring roles

R = responsible, A = accountable, C = consulted, I = informed.

| Activity | SOC analyst | SOC lead | Detection engineer | Incident responder | Vuln management | Cloud platform / IAM team |
|---|---|---|---|---|---|---|
| Alert triage and verdict | R | A | I | I | | |
| Pre-approved containment | R | A | | I | | I |
| Declare incident | C | R | | A | | |
| Rule tuning or suppression | C (submits data) | I | A/R | | | |
| New detection request | R (requests) | C | A/R | C | | |
| Host rebuild, patch | I | | | C | R | A |
| Revoke privileged role, rotate cloud keys beyond one key | C | | | A | | R |
| Case record retention | R | A | | C | | |

See [../incident-responder/](../incident-responder/) for incident lead duties and [../detection-engineer/](../detection-engineer/) for rule ownership.

## Common failure modes

| Failure | What it looks like | Fix |
|---|---|---|
| Closing on the alert title | "Impossible travel, user travelling" with no sign-in data checked | Closure template requires the query output or a link to it |
| Suppressing instead of tuning | Analyst-created suppression rules with no expiry | Suppressions need an expiry date and a detection engineering ticket |
| Escalating with no context | Responder has to rerun all the triage queries | Escalation note template, with queries and results pasted |
| Containment without evidence capture | Host isolated and reimaged before a triage package was collected | Runbooks put evidence steps before rebuild |
| Shift drift | Cases sit unowned over shift change | Handover lists every open case with owner and next action |
| Alert fatigue normalised | Same rule fires 300 times a day and everyone bulk-closes | Weekly noisy rule review; anything over 50/day without a TP in 30 days goes to tuning |
| Trusting the user's word | "User confirmed it was them" accepted from the same possibly compromised mailbox | Confirm out of band (phone from directory, manager, in person) |

## Expectations by level

| Level | Expected to | Interview signals |
|---|---|---|
| Junior (L1) | Follow runbooks exactly, run the given queries, write clear notes, escalate early when unsure, never take actions outside the pre-approved list | Can read a sign-in log row and explain each field; explains when they would escalate; honest about what they do not know |
| Mid (L2) | Investigate without a runbook, write new KQL for a new question, pivot across identity, endpoint and cloud, mentor L1, submit tuning with FP data | Given a process tree, finds the parent that matters; writes a working join between sign-ins and audit logs; describes a case they got wrong and what changed |
| Senior (L3) | Own hunts, shape runbooks and the pre-approved list, run a shift, push detection gaps to engineering, act as first incident lead until IR takes over | Talks in attacker paths, not alerts; can explain token theft vs password theft and what revocation does and does not fix; sets queue priorities under load |

## Files in this folder

- [cheatsheet.md](cheatsheet.md)
- Templates: [alert-triage-record](templates/alert-triage-record.md), [escalation-note](templates/escalation-note.md), [shift-handover](templates/shift-handover.md), [case-closure](templates/case-closure.md)
- Runbooks: [impossible travel / suspicious sign-in](runbooks/impossible-travel-suspicious-signin.md), [MFA fatigue](runbooks/mfa-fatigue.md), [endpoint malware](runbooks/endpoint-malware-alert.md), [suspicious OAuth consent](runbooks/suspicious-oauth-consent.md), [mass file download](runbooks/mass-file-download.md), [cloud privilege escalation](runbooks/cloud-privilege-escalation.md)

References: NIST SP 800-61 Rev. 3 (https://csrc.nist.gov/pubs/sp/800/61/r3/final), MITRE ATT&CK (https://attack.mitre.org/).
