---
title: Incident Response Plan
role: incident-responder
type: template
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Incident Response Plan

Defines who does what during a security incident, how severity is set, and how people are kept informed.

Use when: writing or annually re-approving the organization's IR plan, or onboarding someone into the on-call rotation.

> Keep this plan short enough to read in ten minutes. Detail lives in runbooks. Map sections to NIST SP 800-61 Rev 3 (https://csrc.nist.gov/pubs/sp/800/61/r3/final) and CSF 2.0 functions so auditors can trace coverage. Store a copy outside the corporate tenant (printed or in a separate account) because you may lose access during an incident.

## Template

### 1. Scope and authority

> State which entities, environments and data the plan covers, and who has authority to declare incidents and order containment (including taking production systems offline).

- In scope: <entities, clouds, tenants, regions>
- Out of scope: <for example, physical security, handled by facilities>
- Plan sponsor (accountable executive): <role>
- Authority to declare an incident: <roles>
- Authority to isolate or shut down production: <roles>, without prior approval when severity is <level> or higher
- Approved by: <role>, date <yyyy-mm-dd>

### 2. Roles

> One person can hold more than one role on small incidents. Incident commander and scribe must be different people on Sev 1 and 2.

| Role | Responsibilities | Primary | Backup |
|---|---|---|---|
| Incident commander (IC) | Owns the incident, sets severity, assigns work, makes or escalates decisions, runs the cadence | <role or rota> | <role or rota> |
| Technical lead | Scoping, containment design, directs investigators | | |
| Investigators | Run queries, collect evidence, analyze | | |
| Scribe | Timeline, decision log, action list | | |
| Comms lead | Internal and executive updates, drafts external text for approval | | |
| Legal / privacy counsel | Privilege, notification decisions, law enforcement contact | | |
| Platform owners | Execute containment and recovery in their systems | | |
| Executive sponsor | Business decisions: downtime, ransom stance, external statements | | |

### 3. Severity matrix

> Pick the highest row any single criterion matches. Reassess every status cycle and log reclassifications in the timeline.

| Severity | Criteria (any one) | IC | Status cadence | Exec notified |
|---|---|---|---|---|
| Sev 1 Critical | Confirmed exfiltration of regulated or customer data; ransomware spreading; attacker with admin in production identity or cloud org; customer-facing outage caused by attacker | Senior IR | Every 1 to 2h | Within 1h |
| Sev 2 High | Confirmed compromise of a privileged account or production workload, contained to one system or account; likely data access not yet confirmed | IR | Every 4h | Within 4h |
| Sev 3 Medium | Confirmed compromise of a standard user or non-production system with no sign of spread | IR or senior SOC | Daily | Weekly summary |
| Sev 4 Low | Policy violation or attempted attack with no compromise | SOC | At closure | No |

### 4. Communication

> Name the out-of-band channel now, not during the incident. Assume corporate email and chat may be read by the attacker when identity is compromised.

| Audience | Channel | Owner | When |
|---|---|---|---|
| Responders | <primary chat channel pattern, e.g. #inc-yyyymmdd-short-name> | IC | Continuous |
| Responders (identity compromised) | <out-of-band channel, e.g. separate tenant or phone bridge> | IC | Continuous |
| Executives | [executive-status-update](executive-status-update.md) | Comms lead | Per severity cadence |
| Legal / privacy | Direct, privileged where counsel directs | IC | At Sev 2 or higher declaration |
| Customers / regulators | Per [notification-decision-record](notification-decision-record.md) | Counsel and exec sponsor decide | As decided |
| Staff at large | <internal comms channel> | Comms lead | Only if action needed from staff |

Rules: no incident details in public channels or tickets visible outside the response team. No external statement without counsel approval. Use UTC in all records.

### 5. External contacts

| Contact | Purpose | How to reach | Contract / reference |
|---|---|---|---|
| IR retainer | Surge and forensics | <phone, portal> | <contract id> |
| Cyber insurer | Claim and panel vendors | <phone> | <policy number> |
| Cloud provider support | Abuse, account recovery | <support plan level> | |
| Law enforcement | Reporting, as decided by counsel | <national cyber reporting route> | |

### 6. Phases and runbooks

| CSF 2.0 function | Activities | Artifacts |
|---|---|---|
| Govern | This plan, roles, authority | This document |
| Identify / Protect | Asset inventory, log retention, break-glass, evidence storage | <links> |
| Detect | SOC triage and escalation criteria | ../../soc-analyst/ |
| Respond | Runbooks, timeline, chain of custody | ../runbooks/ |
| Recover | Restore order, validation, lessons learned | [lessons-learned](lessons-learned.md) |

### 7. Readiness

- Tabletop: quarterly. Technical exercise: annually.
- Access test (IR roles in every cloud and tenant): monthly.
- Plan review: annually or after any Sev 1.

## Worked example

### 1. Scope and authority
- In scope: ExampleCo, all AWS accounts under organization root (including 111122223333), Entra tenant example.com, Microsoft 365, AKS and EKS clusters, GitHub org example-co.
- Out of scope: physical security (facilities runbook).
- Plan sponsor: Chief Information Security Officer.
- Authority to declare: on-call IR, SOC shift lead.
- Authority to isolate production: IC for Sev 1 and 2 without prior approval; CTO informed within 30 minutes.
- Approved by: CISO, 2026-11-30.

### 2. Roles
| Role | Primary | Backup |
|---|---|---|
| Incident commander | IR on-call (rota "ir-primary") | IR manager |
| Technical lead | Senior IR engineer on rota | Cloud security lead |
| Scribe | SOC shift lead | Any IR engineer not on investigation |
| Comms lead | Security program manager | Head of corporate comms |
| Counsel | Privacy counsel | External law firm on retainer |
| Executive sponsor | CTO | CISO |

### 3. Severity example applied
Attacker used a stolen access key on IAM user `ci-deployer` in account 111122223333 to create a new user. No data access confirmed. Matches Sev 2 (privileged account compromised, contained to one account). Reclassify to Sev 1 if S3 data reads by the attacker are confirmed.

### 4. Communication
- Responder channel: `#inc-20261203-ci-deployer`.
- Out-of-band: phone bridge plus chat workspace in separate tenant example.net, accounts pre-provisioned for IR rota.
- Exec updates every 4h while Sev 2.

### 5. External contacts
| Contact | How to reach | Reference |
|---|---|---|
| IR retainer | 24x7 hotline in vault entry "IR retainer" | Contract IR-2026-07 |
| Cyber insurer | Claims line in vault entry "Cyber policy" | Policy CY-000000 |
| AWS support | Enterprise support case, severity "Business-critical" | |

## Done when

- [ ] Every role has a primary and a backup, named by role or rota, not by person
- [ ] Severity matrix has objective criteria and a cadence per level
- [ ] Out-of-band channel exists and IR rota has tested access this quarter
- [ ] Authority to isolate production is written and signed
- [ ] External contacts verified within the last 90 days
- [ ] Copy stored outside the corporate tenant
- [ ] Mapped to NIST SP 800-61 Rev 3 and CSF 2.0 functions
- [ ] Approved and dated by the plan sponsor
