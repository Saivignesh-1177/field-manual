# Information Security Analyst: handbook

The generalist who keeps day-to-day security running: user-reported threats, awareness, asset hygiene, access changes, metrics, and first response before a specialist is needed.

Use when: you are starting in the role, hiring for it, scoping what it owns versus SOC, IAM, GRC and IT, or checking whether your week covers what it should.

---

## 1. What the role owns

In small and mid-size organisations the information security analyst is often the only full-time security person below a manager. In larger ones the role sits between the service desk and the specialist teams. Either way it owns the high-volume, people-facing work that keeps exposure low:

| Owns outright | Runs with others | Escalates, does not own |
|---|---|---|
| Phishing report queue and triage | Offboarding security steps (with IT and HR) | Confirmed intrusions (Incident Responder) |
| Security awareness programme | Suspicious login triage (with IAM) | Detection rule engineering (Detection Engineer) |
| Asset inventory standard and reconciliation | Vulnerability follow-up for endpoints (with IT) | Risk acceptance decisions (GRC / risk owner) |
| Security metrics report (monthly) | Evidence collection for audits (with GRC) | Cloud and platform architecture (Cloud Security) |
| Lost or stolen device response | Access review execution (with IAM, GRC) | Legal, regulator or customer notification |
| Security mailbox and ticket queue | Policy exceptions intake | Firewall and network design |

Rule of thumb: if it arrives from a user, a manager or a ticket and it is not yet a confirmed incident, it starts with this role.

---

## 2. Zone-by-zone responsibilities

Zones follow the house map in [shared/zones.md](../../shared/zones.md). Level: **O** owns, **C** contributes, **I** informed or consulted.

### Identity
| Responsibility | Level | Output | Control reference |
|---|---|---|---|
| Triage suspicious sign-in alerts and user reports | O | Triage record, block/reset decision | NIST 800-53 AC-7, IA-2, SI-4 |
| Execute security steps in offboarding | C | Completed offboarding checklist | NIST 800-53 PS-4, AC-2 |
| Run access review campaigns for assigned apps | C | Signed-off review, revocation tickets | NIST 800-53 AC-2(3), ISO 27001:2022 A.5.18 |
| Watch MFA coverage and chase gaps | C | Weekly gap list | NIST 800-53 IA-2(1), IA-2(2) |

### Network
| Responsibility | Level | Output | Control reference |
|---|---|---|---|
| Block malicious URLs and domains reported by users | C | Blocklist change with ticket link | NIST 800-53 SC-7, SI-3 |
| Check that remote access and VPN logs are reaching the SIEM | I | Monthly log source check | NIST 800-53 AU-6 |

### Data
| Responsibility | Level | Output | Control reference |
|---|---|---|---|
| Lost device data exposure assessment | O | Exposure statement per incident | NIST 800-53 SC-28, MP-5 |
| DLP alert first-pass triage | C | Triage notes, false positive tuning requests | NIST 800-53 SC-7(10), ISO 27001:2022 A.8.12 |
| External sharing review (links shared to "anyone") | C | Monthly report of public links | ISO 27001:2022 A.5.14 |

### Workload
| Responsibility | Level | Output | Control reference |
|---|---|---|---|
| Endpoint coverage: EDR, disk encryption, patch level | O | Coverage numbers in metrics report | NIST 800-53 SI-3, SC-28, SI-2 |
| Asset inventory reconciliation | O | Monthly reconciliation diff | NIST 800-53 CM-8, CIS Controls v8 1.1 |
| Endpoint vulnerability follow-up | C | Overdue list sent to owners | NIST 800-53 RA-5 |

### Detection & Response
| Responsibility | Level | Output | Control reference |
|---|---|---|---|
| Phishing triage and purge | O | Phishing triage record | NIST 800-53 IR-4, SI-8 |
| First response for lost device, suspicious login | O | Runbook evidence pack | NIST 800-53 IR-4, IR-6 |
| Escalation to incident response when criteria met | O | Escalation ticket with timeline | NIST 800-53 IR-6 |
| Tabletop participation | C | Actions from [tabletop kit](../../shared/tabletop-exercise-kit.md) | NIST 800-53 IR-3 |

### Governance
| Responsibility | Level | Output | Control reference |
|---|---|---|---|
| Security awareness plan and completion tracking | O | Plan, quarterly completion report | NIST 800-53 AT-2, AT-3, ISO 27001:2022 A.6.3, PCI DSS 4.0.1 12.6 |
| Monthly security metrics report | O | Report to security lead | NIST 800-53 PM-6 |
| Evidence collection for audit requests | C | Evidence files with source and date | per control |
| Exception intake | C | Logged [security exception](../../shared/security-exception.md) | NIST 800-53 PM-9 |

### Delivery
| Responsibility | Level | Output | Control reference |
|---|---|---|---|
| Review change requests that touch security tools | I | Comment on [change request](../../shared/change-request.md) | NIST 800-53 CM-3 |
| Software install requests for endpoints (allowlist checks) | C | Approve, deny, or route | NIST 800-53 CM-7, CM-11 |

### AI Systems
| Responsibility | Level | Output | Control reference |
|---|---|---|---|
| Acceptable-use guidance for AI assistants in awareness content | O | Awareness module and FAQ | NIST AI RMF GOVERN 2.2 (AI risk training) |
| Triage reports of sensitive data pasted into AI tools | C | Triage record, DLP tuning ask | ISO 27001:2022 A.5.14 |
| Inventory of approved AI tools in the asset inventory | C | Tagged inventory entries | NIST 800-53 CM-8 |

---

## 3. Cadence calendar

| Cadence | Task | Time box | Output |
|---|---|---|---|
| Daily | Work the phishing report queue to zero; purge confirmed campaigns | 60 to 90 min | Triage records |
| Daily | Review risky sign-in and impossible travel alerts | 30 min | Closed or escalated alerts |
| Daily | Check security mailbox and ticket queue, assign or answer | 30 min | Queue age under 1 business day |
| Weekly | Endpoint coverage check: EDR missing, encryption off, stale check-in | 45 min | Gap list to IT |
| Weekly | MFA coverage gap list | 15 min | Gap list to IAM |
| Weekly | Offboarding reconciliation: HR leavers vs disabled accounts | 30 min | Mismatch tickets |
| Monthly | Asset inventory reconciliation (MDM vs EDR vs IdP vs finance) | Half day | Reconciliation diff |
| Monthly | Phishing simulation send and results | 2 h | Results in metrics report |
| Monthly | Security metrics report | Half day | [Metrics report](templates/security-metrics-report.md) |
| Monthly | Public sharing link review | 1 h | Revocation list |
| Quarterly | Awareness completion chase and report to managers | 2 h | Completion by department |
| Quarterly | Access review execution for assigned apps | 1 to 3 days | Signed-off reviews |
| Quarterly | Tabletop exercise participation | 2 h | Actions logged |
| Annual | Refresh awareness plan and phishing scenarios | 2 days | [Awareness plan](templates/security-awareness-plan.md) v next |
| Annual | Re-read runbooks against current tooling, fix stale commands | 1 day | Updated runbooks |

---

## 4. First 30 / 60 / 90 days

### Days 1 to 30: learn and stop the bleeding
- [ ] Get read access to: mail admin console, IdP sign-in logs, EDR console, MDM, SIEM, ticket system.
- [ ] Find where users report phishing today. If there is no report button, raise it as the first change.
- [ ] Shadow the phishing queue for a week, then own it. Start filling the [phishing triage record](templates/phishing-triage-record.md).
- [ ] Pull counts: total users, devices in MDM, devices in EDR, users with MFA. Write down the gaps. These are your baseline.
- [ ] Read the existing incident response plan and find who you escalate to, by name of role, after hours.
- [ ] Walk through the [lost device runbook](runbooks/lost-device.md) with IT once so both sides know the steps.

### Days 31 to 60: put structure in
- [ ] Publish the [asset inventory standard](templates/asset-inventory-standard.md) and run the first reconciliation.
- [ ] Agree offboarding SLA with HR and IT. Start the weekly HR-vs-IdP reconciliation.
- [ ] Draft the [awareness plan](templates/security-awareness-plan.md) for the next 12 months. Get sign-off.
- [ ] Ship the first [monthly metrics report](templates/security-metrics-report.md) even if half the numbers are "not yet measured".

### Days 61 to 90: make it measurable
- [ ] Every metric in section 5 has a source query and a named data owner.
- [ ] First phishing simulation sent and results shared by department, not by person.
- [ ] Runbooks tested once each: phishing report, lost device, suspicious login, offboarding.
- [ ] Present a one-page summary of top three gaps using the [executive risk brief](../../shared/executive-risk-brief.md).

---

## 5. How the role is measured

Targets are suggested defaults, tune to your environment.

| # | Metric | Formula | Target | Source |
|---|---|---|---|---|
| 1 | Phishing report time to triage | median(triage_started - reported_at) over month | Under 30 min business hours | Ticket timestamps |
| 2 | Phishing report rate (simulations) | users who reported sim / users who received sim | Above 60% and rising | Simulation platform |
| 3 | Phishing click rate (simulations) | users who clicked / users who received | Under 5% | Simulation platform |
| 4 | Real-phish dwell time | purge_completed - first_delivery for confirmed campaigns | Under 60 min | Mail trace + ticket |
| 5 | Awareness completion | users completed required module / in-scope users | 98% within 30 days of due date | LMS |
| 6 | Endpoint EDR coverage | devices with healthy EDR sensor / devices in inventory | 99% | EDR + inventory |
| 7 | Disk encryption coverage | encrypted laptops / laptops in inventory | 100% | MDM |
| 8 | MFA coverage | enabled users with phishing-resistant or app-based MFA / enabled users | 100% for workforce, 100% phishing-resistant for admins | IdP |
| 9 | Offboarding timeliness | leavers disabled within SLA / total leavers | 100% within 4 h of last working time, 1 h for involuntary | HR feed + IdP audit log |
| 10 | Inventory accuracy | assets matched across 3 sources / total unique assets seen | Above 95% | Reconciliation diff |

Report trends, not single points. A metric with no owner and no query is not a metric yet: mark it "not measured" rather than guessing.

---

## 6. Interfaces (RACI vs neighbours)

R responsible, A accountable, C consulted, I informed. Full method in [shared/raci-matrix.md](../../shared/raci-matrix.md).

| Activity | InfoSec Analyst | SOC Analyst | Incident Responder | IAM Engineer | GRC Analyst | IT / Service Desk | Security Lead |
|---|---|---|---|---|---|---|---|
| User-reported phishing triage | R | C | I | I | I | I | A |
| Confirmed compromise investigation | C | R | A | C | I | I | I |
| Suspicious login first triage | R | C | I | C | I | I | A |
| Account disable on offboarding | C | I | I | R | I | R | A |
| Lost device wipe decision | R | I | C | I | I | R | A |
| Awareness programme | R | I | I | I | C | C | A |
| Asset inventory standard | R | I | I | I | C | C | A |
| Access review campaign | C | I | I | R | A | I | I |
| Monthly metrics report | R | C | C | C | C | I | A |
| Notify regulator or customer | I | I | C | I | C | I | R (with Legal, A) |

---

## 7. Common failure modes

| Failure mode | What it looks like | Fix |
|---|---|---|
| Queue becomes the job | All day spent closing reports, no hygiene work done | Automate verdicts for known-good senders and simulation mails; time-box the queue |
| Blaming clickers | Named lists of people who clicked, sent to managers | Report by department; coach individuals privately; reward reporting |
| Inventory by spreadsheet only | Inventory drifts from reality within a month | Reconcile from systems of record (MDM, EDR, IdP, cloud APIs), spreadsheet is the output not the source |
| Offboarding relies on tickets | Leaver tickets raised late or not at all | Drive from HR system feed; reconcile weekly |
| Wiping too early | Device wiped before checking whether it is evidence in an investigation | Ask "is this device part of an investigation or legal hold?" before wipe |
| Escalating everything | Specialists stop reading escalations | Use written escalation criteria in each runbook |
| Escalating nothing | Real compromise sits in the queue as "phishing, closed" | Any credential entry or attachment execution goes to incident response |
| Metrics nobody reads | Long dashboards, no decisions | Each metric has a target and an owner; report includes "decisions needed" |

---

## 8. Expectations by level

| Area | Junior | Mid | Senior |
|---|---|---|---|
| Triage | Follows runbooks, asks before purging | Purges and blocks independently, spots campaigns across reports | Tunes mail filters, writes new runbooks, mentors |
| Investigation | Reads message headers, checks URLs in a sandbox | Correlates mail trace, sign-in logs and EDR | Decides scope and escalation; leads first hour of an incident |
| Awareness | Runs scheduled modules and simulations | Designs scenarios from real attacks seen | Owns plan, budget, and behaviour metrics |
| Assets | Fixes individual records | Runs reconciliation and chases owners | Defines the standard and gets it adopted |
| Metrics | Pulls numbers on request | Builds the monthly report | Chooses metrics, sets targets, presents to leadership |
| Influence | Works the queue | Raises gaps with IT and IAM leads | Changes process across HR, IT and security |

### Interview signals
- Can explain SPF, DKIM and DMARC results in a real header without notes.
- Asks what evidence to keep before acting on a lost device or compromised account.
- Talks about reporting rate, not just click rate.
- Knows where their own triage could cause harm (purging the wrong message, wiping a held device) and how they would avoid it.
- Red flag: wants to name-and-shame users who click.

---

## 9. Files in this folder

| File | Use |
|---|---|
| [cheatsheet.md](cheatsheet.md) | Commands and checks used most |
| [templates/security-awareness-plan.md](templates/security-awareness-plan.md) | 12-month awareness and simulation plan |
| [templates/phishing-triage-record.md](templates/phishing-triage-record.md) | One record per reported message or campaign |
| [templates/security-metrics-report.md](templates/security-metrics-report.md) | Monthly report to security lead |
| [templates/asset-inventory-standard.md](templates/asset-inventory-standard.md) | What must be in the inventory and how it is kept true |
| [runbooks/phishing-report.md](runbooks/phishing-report.md) | User reports a suspicious message |
| [runbooks/lost-device.md](runbooks/lost-device.md) | Laptop or phone lost or stolen |
| [runbooks/suspicious-login.md](runbooks/suspicious-login.md) | Risky sign-in alert or user reports odd login |
| [runbooks/user-offboarding.md](runbooks/user-offboarding.md) | Security steps when someone leaves |
