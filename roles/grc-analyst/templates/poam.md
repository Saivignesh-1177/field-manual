---
template: poam
owner: <GRC lead role>
version: 1.0
last_reviewed: <YYYY-MM-DD>
next_review: <YYYY-MM-DD, weekly stand-up>
classification: Internal
---

# Plan of Action and Milestones (POA&M)

Purpose: one tracker for every known control weakness, with an owner, milestones and a date, so nothing found is forgotten.
Use when: an audit finding, internal test exception, risk treatment, vulnerability past SLA, pen test result or postmortem action needs tracking to closure. Supports NIST SP 800-53 CA-5 and PM-4, SOC 2 CC4.2, and FedRAMP-style POA&M reporting.

> One item per weakness, not per symptom. If 30 servers miss the same patch for the same reason, that is one item with 30 affected assets. Milestones must be things a person can finish in under 4 weeks.

## 1. Fields

| Field | Rule |
|---|---|
| POA&M ID | POA-<YYYY>-<nnn> |
| Weakness | What is wrong, in one sentence |
| Source | Audit (name), internal test (control ID), pen test, vuln scan, incident (postmortem ID), risk treatment (risk ID) |
| Control IDs affected | Internal plus framework IDs |
| Affected assets | Names or count with link to list |
| Severity | Critical / High / Medium / Low (see 2) |
| Owner (role) | One role |
| Resources needed | People, money, tooling |
| Milestones | Numbered, each with a date |
| Scheduled completion | Date |
| Status | Open / In progress / Delayed / Pending verification / Closed / Risk accepted |
| Delay reason | Required if Delayed |
| Compensating control | Required if past due |
| Closure evidence | What proves it is fixed, plus verification by GRC |

## 2. Severity and due dates

Suggested defaults, tune to your environment. Where a framework sets its own deadline for a finding type, the framework deadline wins.

| Severity | Typical source | Due date from opened |
|---|---|---|
| Critical | Control absent for regulated data, exploited weakness, qualified audit opinion risk | 30 days |
| High | Audit exception, high pen test finding, control failure on in-scope system | 90 days |
| Medium | Partial control, documentation gap with evidence of operation | 180 days |
| Low | Improvement opportunity | 365 days |

> If your vulnerability management standard has its own SLAs (for example PCI 6.3.3 requires critical security patches within one month of release), those SLAs win for vulnerability-sourced items.

## 3. Rules

1. Dates move only with GRC agreement and a recorded reason. Track the original date and the current date; report both.
2. Twice delayed means escalation to the risk owner's executive.
3. "Closed" requires evidence and a GRC re-test, not the owner saying it is done. Use "Pending verification" until then.
4. If the owner decides not to fix, the item moves to risk acceptance ([risk-acceptance.md](risk-acceptance.md)), and the POA&M records the acceptance ID.

## Worked example

> Fictional data.

| ID | Weakness | Source | Controls | Assets | Sev | Owner | Milestones | Orig due | Current due | Status | Evidence of closure |
|---|---|---|---|---|---|---|---|---|---|---|---|
| POA-2026-040 | 9 standing Global Administrator assignments | Risk R-2026-014 | IAM-07; NIST AC-6; ISO 8.2; SOC 2 CC6.3 | Entra tenant | High | Head of IT Operations | 1. PIM licences assigned (2026-11-30) done; 2. Roles converted to eligible for 7 admins (2026-12-20); 3. Approval workflow and 4h max activation (2027-01-15); 4. 2 break-glass accounts documented and monitored (2027-01-31) | 2027-02-28 | 2027-02-28 | In progress | `Get-MgRoleManagementDirectoryRoleAssignmentSchedule` export showing 2 permanent, PIM activation log sample |
| POA-2026-066 | Contractor end dates not captured, delayed deprovisioning | SOC 2 2026 ERL-05 deviation | IAM-05; SOC 2 CC6.2; NIST PS-4 | IdP, HRIS | High | HR Ops Manager | 1. Mandatory end date field on contractor request (2026-11-15) done; 2. Backfill end dates for 212 active contractors (2026-12-15); 3. Daily IdP job disables at end date (2027-01-15) | 2027-01-15 | 2027-01-31 | Delayed (HRIS vendor change window moved) | Re-test 25 contractor leavers in Q1 2027 |
| POA-2026-081 | Ruleset allows approver to push unreviewed final commit | Internal test CHG-02 | CHG-02; SOC 2 CC8.1; PCI 6.5.1 | 14 production repos | Medium | Eng Productivity Lead | 1. Enable last-push approval in ruleset (2026-11-10) done | 2027-04-30 | 2026-11-10 | Pending verification | Ruleset export plus re-test sample of 25 PRs |

**Delay record, POA-2026-066:** original date 2027-01-15, new date 2027-01-31, reason HRIS vendor change freeze, compensating control: weekly manual report of contractors past PO end date reviewed by IAM until automation lands.

### Monthly summary for leadership

| Severity | Open | Overdue | Closed this month | Oldest open (days) |
|---|---|---|---|---|
| Critical | 0 | 0 | 1 | n/a |
| High | 6 | 1 | 2 | 74 |
| Medium | 14 | 3 | 5 | 151 |
| Low | 9 | 0 | 2 | 210 |

## Done when

- [ ] Every finding, exception and treatment from any source has a POA&M item within 5 business days.
- [ ] Every item has one owner role, milestones under 4 weeks each, and a due date per severity.
- [ ] Original and current due dates both visible.
- [ ] Delayed items have a reason and compensating control.
- [ ] Closure needs evidence and GRC verification.
- [ ] Monthly summary sent with overdue count and oldest age.
