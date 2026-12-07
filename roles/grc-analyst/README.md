# GRC Analyst: Handbook

Purpose: what a governance, risk and compliance analyst owns, how the work is paced, and how it is judged.
Use when: starting in the role, hiring for it, setting goals for it, or working out who does what between GRC and engineering.

## What this role owns

The GRC analyst keeps three things true at all times:

1. **The organisation knows its risks.** There is a current risk register, each risk has a named owner, a score, a treatment decision and a date.
2. **Controls exist and work.** Every control the organisation claims (to auditors, customers, regulators) maps to a real mechanism, has an owner, and has evidence that it operated during the period.
3. **Commitments are tracked to closure.** Audit findings, POA&M items, exceptions and risk acceptances have owners, due dates and a visible path to done.

The role does not build controls. Engineers do. GRC decides what "good" looks like, proves whether it happened, and makes the gap visible to the people who fund the fix.

Official sources referenced across this folder (cite by ID, read the source, do not copy it):

| Framework | Source |
|---|---|
| NIST SP 800-53 Rev. 5 | https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final |
| ISO/IEC 27001:2022 | https://www.iso.org/standard/27001 |
| AICPA Trust Services Criteria (2017, revised points of focus 2022) | https://www.aicpa-cima.com/resources/download/2017-trust-services-criteria-with-revised-points-of-focus-2022 |
| HIPAA Security Rule (45 CFR Part 164 Subpart C) | https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164/subpart-C |
| PCI DSS v4.0.1 | https://www.pcisecuritystandards.org/document_library/ |

HIPAA: Status as of 2026-12-07 (checked against the Federal Register and the Unified Agenda, RIN 0945-AA22): the HIPAA Security Rule in force is 45 CFR Part 164 Subpart C as currently codified. The January 2025 proposed rule "HIPAA Security Rule To Strengthen the Cybersecurity of Electronic Protected Health Information" (NPRM, 90 FR 898, 2025-01-06) has not been published as a final rule; the Unified Agenda lists it as a long-term action with final action targeted for 07/2027. All HIPAA citations in this folder are to the current rule. Re-check before relying on them.

## Zone-by-zone responsibilities

GRC is the owner of the Governance zone and a contributor or consultant everywhere else. In each zone the analyst asks the same three questions: what is the requirement, who owns the control, what evidence proves it ran.

### Identity
| Responsibility | GRC does | Engineering does | Typical control IDs |
|---|---|---|---|
| Access reviews | Schedules, samples, chases sign-off, files evidence | Exports entitlements, removes access | NIST AC-2, ISO 5.18, SOC 2 CC6.2/CC6.3, PCI 7.2.4 |
| Joiner/mover/leaver | Tests timeliness against policy SLA | Runs the process | NIST PS-4, PS-5, ISO 5.18/6.5, HIPAA 164.308(a)(3)(ii)(C) |
| MFA coverage | Tracks coverage metric, raises exceptions | Enforces MFA | NIST IA-2, ISO 8.5, PCI 8.4 |
| Privileged access | Reviews standing admin count and justification | Runs PIM/JIT | NIST AC-6, ISO 8.2, SOC 2 CC6.3 |

### Network
| Responsibility | GRC does | Engineering does | Typical control IDs |
|---|---|---|---|
| Boundary rules review | Requires a periodic rule review, samples rule justifications | Maintains firewalls, security groups | NIST SC-7, ISO 8.20/8.22, PCI 1.2, 1.3 |
| Scope (PCI, regulated data) | Owns scope document and data-flow diagram sign-off | Provides segmentation evidence | PCI 12.5.2, NIST PL-2 |
| Encryption in transit | Confirms standard exists and is tested | Configures TLS | NIST SC-8, ISO 8.24, PCI 4.2.1, HIPAA 164.312(e)(1) |

### Data
| Responsibility | GRC does | Engineering does | Typical control IDs |
|---|---|---|---|
| Classification policy | Writes and maintains policy, checks labelling adoption | Applies labels, tooling | ISO 5.12/5.13, SOC 2 C1.1 |
| Retention and disposal | Owns retention schedule, samples disposal evidence | Implements lifecycle rules | ISO 8.10, SOC 2 C1.2, HIPAA 164.310(d)(2)(i) |
| Encryption at rest, key management | Tests key rotation and access evidence | Runs KMS | NIST SC-12, SC-28, PCI 3.5, 3.6, 3.7 |
| Backup | Confirms restore tests happened | Runs backups and restore tests | NIST CP-9, ISO 8.13, SOC 2 A1.2, HIPAA 164.308(a)(7)(ii)(A) |

### Workload (compute, containers, serverless)
| Responsibility | GRC does | Engineering does | Typical control IDs |
|---|---|---|---|
| Vulnerability management SLA | Defines SLA in policy, reports aging, raises POA&M items | Scans and patches | NIST RA-5, SI-2, ISO 8.8, PCI 6.3.3, 11.3 |
| Secure configuration baseline | Ensures a baseline is approved and measured | Builds hardened images | NIST CM-2, CM-6, ISO 8.9, PCI 2.2 |
| Malware protection | Checks coverage evidence | Deploys EDR | NIST SI-3, ISO 8.7, PCI 5.2, SOC 2 CC6.8 |

### Detection & Response
| Responsibility | GRC does | Engineering does | Typical control IDs |
|---|---|---|---|
| Incident response plan | Owns the plan document, annual review, tabletop schedule | Runs incidents | NIST IR-8, ISO 5.24, PCI 12.10.1, HIPAA 164.308(a)(6) |
| Logging and retention | Confirms log sources and retention meet requirement | Ships logs, builds detections | NIST AU-2, AU-11, ISO 8.15, PCI 10.5.1 |
| Lessons learned | Tracks postmortem actions to closure | Writes postmortems | ISO 5.27, NIST IR-4 |

### Governance (risk, compliance, evidence): owner
| Responsibility | GRC does | Typical control IDs |
|---|---|---|
| Risk register and assessment | Owns method, facilitates assessments, reports to leadership | NIST RA-3, PM-9, ISO clause 6.1.2, SOC 2 CC3.1-CC3.4, HIPAA 164.308(a)(1)(ii)(A)/(B) |
| Policy set | Writes, routes for approval, publishes, reviews annually | NIST xx-1 controls, ISO 5.1, SOC 2 CC5.3, PCI 12.1.1, 12.1.2, HIPAA 164.316 |
| Audit management | Runs audits end to end | ISO 5.35, NIST CA-2, SOC 2 CC4.1 |
| POA&M and findings | Owns tracker, chases, reports | NIST CA-5, PM-4, SOC 2 CC4.2 |
| Third-party risk | Owns intake, questionnaire, review, re-review | NIST SR-6, SA-9, ISO 5.19-5.22, SOC 2 CC9.2, PCI 12.8, HIPAA 164.308(b)(1) |
| Exceptions | Owns process and register | NIST CA-5, PM-4 (via POA&M) |

### Delivery (CI/CD, IaC, supply chain)
| Responsibility | GRC does | Engineering does | Typical control IDs |
|---|---|---|---|
| Change management | Samples changes for approval and test evidence | Enforces branch protection, pipelines | NIST CM-3, ISO 8.32, SOC 2 CC8.1, PCI 6.5.1 |
| Secure development | Confirms SDLC policy and training exist, samples security reviews | Runs SAST, reviews | NIST SA-8, SA-11, ISO 8.25-8.29 |
| Separation of environments | Tests that prod access is restricted | Builds the separation | ISO 8.31, NIST CM-5 |

### AI Systems
| Responsibility | GRC does | Engineering does | Reference |
|---|---|---|---|
| AI use policy and inventory | Writes acceptable-use rules, keeps a register of AI systems and vendors | Registers models and integrations | NIST AI RMF (Govern, Map), ISO/IEC 42001 |
| AI vendor review | Adds AI-specific questions to vendor review (training on customer data, retention, model hosting region) | Supplies architecture | ISO 5.19-5.23, SOC 2 CC9.2 |
| AI risk entries | Adds risks for prompt injection, data leakage, unreviewed output to the register | Builds guardrails | NIST AI 600-1 (Generative AI profile) |

See [../../shared/zones.md](../../shared/zones.md) for the cross-role map.

## Cadence calendar

| Cadence | Work |
|---|---|
| Daily | Triage the GRC inbox (vendor intake, exception requests, customer questionnaires). Update any audit request list in flight. 15 minutes on the POA&M board: anything due this week without progress gets a nudge. |
| Weekly | POA&M and findings stand-up with control owners (30 min). Customer security questionnaire queue. Vendor review queue. Check new systems or vendors from procurement and change tickets that need scoping. |
| Monthly | Metrics pack (see below) to security leadership. Risk register delta review: new risks, changed scores, expired acceptances. Evidence collection for continuous controls (vuln SLA, MFA coverage, backup success). Exception expiry check. |
| Quarterly | User access reviews (in-scope systems). Risk committee meeting with risk owners. Control self-assessment for a rotating set of control families. Vendor re-review for critical vendors due this quarter. Board or executive risk brief ([../../shared/executive-risk-brief.md](../../shared/executive-risk-brief.md)). |
| Semi-annual | PCI DSS 7.2.4 account review cycle if in scope (at least once every six months). Internal audit sample of a framework area. Tabletop exercise with Detection & Response ([../../shared/tabletop-exercise-kit.md](../../shared/tabletop-exercise-kit.md)). |
| Annual | Policy review cycle. Enterprise risk assessment refresh (also HIPAA risk analysis if applicable). External audits (SOC 2 Type II period end, ISO surveillance or recertification, PCI ROC/SAQ). Scope confirmation (PCI 12.5.2). Security awareness programme sign-off. Control crosswalk refresh against new framework versions. |

## First 30 / 60 / 90 days

| Window | Goals | Output |
|---|---|---|
| Days 1-30: learn and inventory | Find every compliance obligation (contracts, certifications, regulators). Collect existing policies, last audit reports, open findings, risk register. Meet each control owner. Learn the audit calendar. | Obligations list. One-page "state of GRC" with open findings count, overdue items, next audit date. Gaps you found but have not fixed yet. |
| Days 31-60: stabilise | Put every open finding and exception into one POA&M tracker with owners and dates. Re-score the top 20 risks with the house method. Build the control crosswalk for the frameworks in use. Fix the next audit's readiness tracker. | Single POA&M. Re-scored register. Crosswalk v1. Readiness tracker with RAG per control. |
| Days 61-90: run the machine | Run one full quarterly access review end to end. Publish the first monthly metrics pack. Automate at least three evidence pulls (for example IAM credential report, MFA registration, policy compliance state). Present the risk register to leadership with three decisions requested. | Completed access review with evidence. Metrics pack. Evidence scripts in version control. Recorded risk decisions. |

## How the role is measured

Targets are suggested defaults, tune to your environment.

| # | Metric | Formula | Target | Why it matters |
|---|---|---|---|---|
| 1 | Control test pass rate | controls tested effective / controls tested in period | >= 95% | Shows controls run as designed before the auditor finds out. |
| 2 | Overdue POA&M items | open items past due date / total open items | <= 10% | Commitments that slip silently become audit exceptions. |
| 3 | Mean age of open high/critical findings | sum(today - opened date) / count, for high + critical | <= 60 days | Measures follow-through on what matters. |
| 4 | Risk register currency | risks reviewed in last 90 days / total open risks | 100% for high and critical, >= 90% overall | A stale register is decoration. |
| 5 | Risks above appetite without decision | count of risks with residual score above appetite and no treatment or acceptance on file | 0 | Leadership must own every risk above appetite. |
| 6 | Access review completion on time | reviews signed off by due date / reviews due | 100% | Most common SOC 2 and PCI exception area. |
| 7 | Evidence first-pass acceptance | evidence items accepted by auditor without re-request / items submitted | >= 90% | Measures evidence quality, cuts audit cost. |
| 8 | Policy currency | policies reviewed and approved within 12 months / total policies | 100% | Expired policy is a direct finding under ISO 5.1, PCI 12.1.2. |
| 9 | Vendor review coverage | critical and high vendors with current review (within 12 months) / critical and high vendors | 100% | Supply chain is a top breach path. |
| 10 | Exceptions past expiry | active exceptions past end date / active exceptions | 0% | An expired exception is an unapproved risk. |

Report these monthly using [../../shared/kpi-kri-dashboard.md](../../shared/kpi-kri-dashboard.md). Show trend (last 6 months), not only the current number.

## Interfaces: RACI with neighbouring roles

R = Responsible, A = Accountable, C = Consulted, I = Informed. Full matrix template: [../../shared/raci-matrix.md](../../shared/raci-matrix.md).

| Activity | GRC Analyst | CISO / Security lead | Control owner (eng) | IAM Engineer | InfoSec Analyst | SOC Analyst | Cloud / DevOps | Legal / Privacy |
|---|---|---|---|---|---|---|---|---|
| Risk register maintenance | R | A | C | C | C | I | C | C |
| Risk acceptance | R (prepare) | A (or exec per threshold) | C | I | I | I | C | C |
| Policy authoring and review | R | A | C | C | C | I | C | C |
| External audit coordination | R | A | R (evidence) | R (identity evidence) | C | C | R (infra evidence) | I |
| Control testing (internal) | R | A | C | C | C | I | C | I |
| Quarterly access review | R (run) | I | A (per system: system owner approves) | R (export, remove) | C | I | C | I |
| POA&M tracking | R | A | R (remediation) | R | R | R | R | I |
| Vendor security review | R | A | C | C | C | I | C | R (contract) |
| Incident response | C (regulatory notice, evidence) | A | R | R | R | R | R | R (notification) |
| Security exception | R (process) | A | R (request) | C | C | I | C | I |

## Common failure modes

| Failure | What it looks like | Fix |
|---|---|---|
| Screenshot compliance | Evidence is a folder of screenshots with no date, system or query shown. Auditor re-requests half of it. | Every evidence item records: system, query or path, timestamp, who pulled it, hash. Prefer exports and API output over images. |
| Register with no owners | Risks owned by "IT" or "Security". Nothing moves. | Owner is a named role holder with budget authority. No owner, no entry. |
| Framework-first thinking | Team implements controls to satisfy the auditor, misses real threats. | Start from risks and threats, then map to frameworks with the crosswalk. |
| Policy says what nobody does | Policy promises 24-hour patching; reality is 30 days. Auditor tests the policy as written and finds exceptions. | Write policy to what you can prove, then tighten. Measure before committing. |
| Exceptions forever | Exceptions with no expiry or renewed by default. | Max 12 months, renewal needs fresh justification and compensating control evidence. |
| Audit fire drill | Evidence gathered only in the month before the audit. | Continuous evidence collection monthly, readiness tracker green 30 days before fieldwork. |
| Spreadsheet sprawl | Five versions of the risk register. | One system of record. Others are read-only views. |
| Scoring theatre | Every risk scored 3x3 = 9. | Use the anchored scale definitions in the risk register template; challenge anything clustered in the middle. |
| GRC as gatekeeper | Engineering routes around GRC. | Publish SLAs for reviews (for example vendor review in 10 business days), offer pre-approved patterns. |

## Expectations by level

| Area | Junior | Mid | Senior |
|---|---|---|---|
| Audits | Runs evidence request list for assigned controls, follows up, files evidence correctly | Runs a full audit cycle for one framework, handles auditor questions, negotiates sample scope | Owns multi-framework audit strategy, reduces duplicate testing via crosswalk, manages auditor relationship and findings responses |
| Risk | Records risks, keeps register current | Facilitates risk workshops, scores consistently, writes treatment plans | Sets risk method and appetite statement with leadership, presents to board, introduces quantification where it adds value |
| Controls | Executes test procedures as written | Writes test procedures, designs sampling, judges design vs operating effectiveness | Designs control framework, rationalises controls, decides what to automate |
| Technical | Reads cloud console and exports, runs provided scripts | Pulls evidence via CLI and APIs, reads IAM policies and logs | Builds continuous control monitoring, reviews architecture for compliance impact |
| Influence | Polite persistent follow-up | Gets control owners to commit dates | Gets executives to accept or fund risk decisions |

## Interview signals

| Strong signal | Weak signal |
|---|---|
| Explains the difference between design and operating effectiveness with an example | Recites framework names without saying what any control tests |
| Asks "what evidence proves this ran for the whole period" | Accepts a policy document as evidence a control operated |
| Can describe a risk they scored, the treatment chosen, and why | Calls every gap "high risk" |
| Has pulled evidence from a system themselves (export, API, query) | Has only ever received screenshots from others |
| Knows when to say "this is a risk acceptance, not an exception" | Mixes up risk, issue, finding and exception |
| Writes plainly; can turn a finding into a one-line ask for an executive | Long memos, no decision requested |

## Files in this folder

| File | Use |
|---|---|
| [cheatsheet.md](cheatsheet.md) | Commands, evidence pulls, scoring and sampling rules on one page |
| [templates/risk-register.md](templates/risk-register.md) | Risk register with scoring method |
| [templates/risk-acceptance.md](templates/risk-acceptance.md) | Formal risk acceptance |
| [templates/control-test-procedure.md](templates/control-test-procedure.md) | Control test procedure and workpaper |
| [templates/evidence-request-list.md](templates/evidence-request-list.md) | Evidence request list (PBC list) |
| [templates/policy-template.md](templates/policy-template.md) | Policy document |
| [templates/poam.md](templates/poam.md) | Plan of action and milestones |
| [templates/audit-readiness-tracker.md](templates/audit-readiness-tracker.md) | Audit readiness tracker |
| [templates/vendor-security-review.md](templates/vendor-security-review.md) | Vendor questionnaire and review |
| [templates/control-crosswalk.md](templates/control-crosswalk.md) | NIST / ISO / SOC 2 / HIPAA / PCI crosswalk |
| [runbooks/audit-kickoff-to-report.md](runbooks/audit-kickoff-to-report.md) | Running an external audit |
| [runbooks/quarterly-access-review.md](runbooks/quarterly-access-review.md) | User access review |
| [runbooks/annual-policy-review.md](runbooks/annual-policy-review.md) | Policy review cycle |
| [runbooks/framework-gap-assessment.md](runbooks/framework-gap-assessment.md) | Gap assessment for a new framework |

Related shared templates: [security exception](../../shared/security-exception.md), [decision record](../../shared/decision-record.md), [change request](../../shared/change-request.md), [incident postmortem](../../shared/incident-postmortem.md), [project security review](../../shared/project-security-review.md), [threat model](../../shared/threat-model.md).
