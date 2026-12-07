---
owner: <incident-response-lead-role>
version: 1.0
review_date: <yyyy-mm-dd>
exercise_id: <TTX-yyyy-qn>
---

# Tabletop exercise kit

Everything needed to plan, run, score, and follow up a discussion-based incident exercise: scenario, timed injects, facilitator script, scoring rubric, and after-action report.

Use when: quarterly IR practice, after a new or changed playbook, before a major launch, after a reorg changes who is on call, or when a framework requires periodic plan testing (NIST SP 800-53 IR-3, CP-4; ISO/IEC 27001:2022 Annex A 5.24, 5.30; SOC 2 CC7.4, CC7.5; PCI DSS 4.0.1 Req 12.10.2; HIPAA Security Rule 164.308(a)(7)(ii)(D)).

> Planning rules (durations, counts and score thresholds in this kit are suggested defaults, tune to your environment)
> - Pick 3 to 5 objectives first, then build the scenario to test them. A scenario with no objectives becomes storytelling.
> - Players: decision makers who would actually be paged. Observers do not speak. One facilitator, one scribe, one timekeeper.
> - 90 to 120 minutes. 5 to 8 injects. Leave 20 minutes for the hot wash.
> - Use your real playbooks, real contact lists, real tools (read-only). Problems with those artifacts are the most valuable findings.
> - No-fault. Score the process and the plan, not the people.
> - Send players only the starting situation in advance, never the injects.

## 1. Plan
| Item | Value |
|---|---|
| Date / duration | |
| Objectives (3-5, each testable) | |
| Playbooks under test | |
| Players (roles) | |
| Facilitator / scribe / timekeeper | |
| Out of scope | |
| Ground rules | |

## 2. Scenario
> Starting situation (what players know at minute 0), and the hidden truth (facilitator only).

## 3. Inject schedule
| # | Time | Inject (what players receive) | Delivered as | Expected decisions | Objective tested | Facilitator prompts if stuck |
|---|---|---|---|---|---|---|

## 4. Scoring rubric
> Score each objective 0-3 during the hot wash with players. Average ≥ 2.0 = plan is fit for purpose. Any 0 = action item with 30-day due date.

| Score | Meaning |
|---|---|
| 0 | Not done, or nobody knew who should do it |
| 1 | Done late or by improvising; plan silent or wrong |
| 2 | Done per plan with minor gaps (time, missing contact, unclear handoff) |
| 3 | Done per plan, on time, with evidence that it would work for real |

| Objective | Score | Evidence (what the team said or did) | Gap |
|---|---|---|---|

Also time these, against your targets: minutes to declare an incident, minutes to first containment decision, minutes to first executive notification, minutes to legal/privacy engagement.

## 5. Hot wash questions
1. What would have happened at 2 a.m. on a holiday?
2. What did you need that you did not have (access, contact, tool, authority)?
3. Which decision took longest, and why?
4. Where did the playbook disagree with what you actually did?
5. What one change would help most?

## 6. After-action report
| Section | Content |
|---|---|
| Summary | |
| Scores and timings | |
| Strengths | |
| Gaps | |
| Actions (owner role, due, ticket) | |
| Playbook changes made | |

---

## Worked example: "Locked out" (ransomware with data theft)

**Plan**
| Item | Value |
|---|---|
| Date | 2026-11-18, 110 min |
| Objectives | O1 declare and assign IC within 15 min of inject 2; O2 decide on isolating the file server cluster with business impact understood; O3 engage legal/privacy and decide notification path; O4 confirm backups are clean before restore; O5 executive and customer communications approved and consistent |
| Playbooks | IR-PB-03 Ransomware, COMMS-PB-01 Crisis comms |
| Players | Incident commander (security lead), SOC lead, IT ops lead, cloud-engineer, legal counsel, privacy officer, communications lead, CFO delegate |
| Out of scope | Actual negotiation with threat actor (discussion only) |

**Scenario.** Minute 0: Friday 17:40 local. The service desk has 4 tickets saying shared drive files will not open. Hidden truth: an attacker used a VPN account without MFA (contractor, left 3 months ago, never disabled) 9 days ago, harvested credentials, exfiltrated 60 GB from the finance share, and launched encryption 20 minutes ago.

**Injects**
| # | Time | Inject | As | Expected decisions | Obj | Prompts |
|---|---|---|---|---|---|---|
| 1 | 0:00 | Service desk tickets: "files renamed .lkd" | Ticket screenshot | SOC triages, checks EDR | O1 | Who gets paged first? |
| 2 | 0:10 | EDR alerts on 14 servers, mass file rename, shadow copy deletion | Alert export | Declare SEV1, name IC, open bridge | O1 | Who has authority to declare? |
| 3 | 0:25 | IT ops: "if we pull the file cluster off network, payroll run tonight fails" | Verbal from IT lead | Isolate vs. keep running; CFO delegate input | O2 | What is the cost of 1 more hour of encryption? |
| 4 | 0:40 | Ransom note names finance data and threatens leak in 72 h; sample files on leak site | Printed note | Treat as data breach; engage legal and privacy; preserve evidence | O3 | Which regulators and contracts have clocks? |
| 5 | 0:55 | Log review shows VPN login from contractor account without MFA | SIEM query result | Disable account, force review of all VPN accounts, reset credentials | O1, O2 | Who can disable accounts after hours? |
| 6 | 1:05 | Backup team: last 2 nightly backups contain encrypted files; weekly backup 6 days old looks clean but was taken after initial access | Verbal | Restore point choice; scan before restore | O4 | How do you know the backup has no persistence? |
| 7 | 1:15 | Reporter emails press office asking for comment | Email | Holding statement, single spokesperson, align with customer notice | O5 | Who approves external text? |

**Scores (hot wash)**
| Objective | Score | Evidence | Gap |
|---|---|---|---|
| O1 | 2 | SEV1 declared at 0:14; IC named | Bridge link in playbook was dead; 6 min lost |
| O2 | 1 | Isolation agreed at 0:38 after debate | Playbook gives no authority to isolate business-critical systems; CFO delegate unsure of their own authority |
| O3 | 2 | Legal engaged at 0:42 | Contract notification clocks not listed anywhere; legal had to search |
| O4 | 1 | Team planned to restore weekly backup | No step to check backups for attacker persistence; no immutable backup copy |
| O5 | 3 | Holding statement drafted from template in 8 min, approved by IC + legal | None |

Average 1.8, below 2.0. Timings: declare 14 min (target 15), containment decision 38 min (target 30).

**Actions**
| Action | Owner | Due |
|---|---|---|
| Pre-authorize IC to isolate any system during SEV1, signed by COO | Security lead | 2026-12-15 |
| Fix bridge link; monthly link check in on-call handoff | SOC lead | 2026-11-25 |
| Contract and regulatory notification clock table in IR-PB-03 | Legal + grc-analyst | 2026-12-31 |
| Add backup integrity scan and restore-point selection steps; fund immutable backups | IT ops lead | 2027-01-31 |
| Quarterly stale VPN account review tied to HR leaver feed | iam-engineer | 2026-12-15 |

## Done when
- [ ] 3-5 testable objectives written before the scenario.
- [ ] Every inject maps to at least one objective and has facilitator prompts.
- [ ] Players are the real decision makers or named delegates with authority.
- [ ] Real playbooks and contact lists used during the session.
- [ ] Each objective scored 0-3 with evidence; timings recorded against targets.
- [ ] Every score of 0 or 1 has an action with owner and due date.
- [ ] After-action report issued within 5 business days; playbooks updated.
- [ ] Attendance and report stored as evidence for plan-testing controls.
