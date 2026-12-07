---
template: audit-readiness-tracker
owner: <GRC lead role>
version: 1.0
last_reviewed: <YYYY-MM-DD>
next_review: <YYYY-MM-DD, weekly from T-90 days>
classification: Internal
---

# Audit Readiness Tracker

Purpose: show, control by control, whether you will pass the next audit, and what has to happen before fieldwork to make sure you do.
Use when: from 90 days before any external audit (SOC 2, ISO 27001 surveillance or recertification, PCI DSS assessment, HIPAA evaluation, customer audit) until the report is issued.

> Readiness is a status per control, not per framework. Use the [control crosswalk](control-crosswalk.md) so one control's readiness counts for every framework it maps to.

## 1. Engagement summary

| Field | Value |
|---|---|
| Audit | |
| Framework(s) and version | |
| Scope (systems, locations, entities) | |
| Period | |
| Fieldwork dates | |
| Report due | |
| Exec sponsor (role) | |
| Overall status | Green / Amber / Red |

## 2. RAG definitions

| Status | Meaning |
|---|---|
| Green | Design effective, evidence for the full period collected and self-tested, no open exceptions |
| Amber | Control works but evidence incomplete, or an exception exists with a known explanation and remediation |
| Red | Control missing, not operating, or evidence cannot be produced for part of the period |
| Grey | Not applicable; justification recorded (needed for ISO Statement of Applicability, PCI N/A responses) |

## 3. Milestones

| T-minus | Milestone | Done |
|---|---|---|
| T-90 | Scope confirmed in writing with auditor; control list frozen | |
| T-75 | Readiness self-assessment completed for all controls | |
| T-60 | All Red items have POA&M owners and dates; populations pulled for first half of period | |
| T-45 | Internal dry-run testing of high-risk controls (access, change, vulnerability, incident) | |
| T-30 | No Red items without an agreed explanation; management response drafted for known exceptions | |
| T-14 | Evidence request list pre-loaded to portal; walkthrough schedule set with control owners | |
| T-7 | Control owner briefing (how to answer, what not to volunteer, who to escalate to) | |
| T-0 | Fieldwork begins; daily stand-up | |
| T+n | Draft report reviewed for factual accuracy; management responses submitted | |

## 4. Control readiness table

| Control ID | Description | Framework IDs | Owner | Design | Evidence collected through | Self-test result | Status | Open item | Notes |
|---|---|---|---|---|---|---|---|---|---|

## Worked example

> Fictional. Example Payments Ltd, SOC 2 Type II (Security, Availability, Confidentiality), period 2026-01-01 to 2026-12-31, fieldwork 2027-01-18. Snapshot at T-45 (2026-12-04).

**Overall status: Amber.** 52 controls: 41 Green, 8 Amber, 2 Red, 1 Grey.

| Control ID | Description | Framework IDs | Owner | Design | Evidence through | Self-test | Status | Open item | Notes |
|---|---|---|---|---|---|---|---|---|---|
| GOV-01 | Policies approved annually | CC5.3, CC2.1 | GRC Analyst | Effective | 2026-11-30 | Pass | Green | | |
| RSK-01 | Annual risk assessment | CC3.1, CC3.2 | GRC Lead | Effective | 2026-10-15 | Pass | Green | | Committee minutes filed |
| IAM-04 | Quarterly access review | CC6.2, CC6.3 | System owners via GRC | Effective | Q3 2026 | 1 exception (Q2 CRM review signed 9 days late) | Amber | POA-2026-058 closed | Explanation and evidence of completion ready |
| IAM-05 | Leaver access removed in 4h | CC6.2 | IAM Engineer | Effective | 2026-11-30 | 2 of 25 late | Amber | POA-2026-066 | Expect deviation in report; management response drafted |
| IAM-07 | Privileged access JIT | CC6.3 | Head of IT Ops | Ineffective until 2027 | n/a | Fail | Red | POA-2026-040 | Cannot be fixed within period; disclose; ensure compensating monitoring of admin sign-ins is evidenced |
| CHG-02 | Peer review before merge | CC8.1 | Eng Productivity | Effective | 2026-11-30 | 1 of 40 | Amber | POA-2026-081 | Fix applied 2026-11-10 |
| BCK-02 | Quarterly restore test | A1.2, A1.3 | SRE Lead | Effective | Q3 only | Q4 test not done | Red | POA-2026-090 due 2026-12-15 | Must run before 2026-12-31 or it is an exception |
| VUL-01 | Critical vulns fixed in 30 days | CC7.1 | Cloud Platform Lead | Effective | 2026-11-30 | Pass | Green | | |
| PHY-01 | Data centre physical access | CC6.4 | n/a | n/a | n/a | n/a | Grey | | Carved out: cloud provider; subservice org SOC 2 report reviewed (VND-003) |

**Top three actions this week:**
1. SRE Lead to run and document Q4 restore test by 2026-12-15 (BCK-02).
2. Head of IT Ops to export daily admin sign-in alert evidence for the full period as compensating control (IAM-07).
3. GRC to finish management responses for IAM-05 and IAM-07 and route to CISO.

## Done when

- [ ] Scope and control list agreed with auditor in writing.
- [ ] Every control has a RAG status with a date and owner.
- [ ] Every Red and Amber has a POA&M link and a plan before fieldwork.
- [ ] Carve-outs and N/A items have recorded justification and subservice reports reviewed.
- [ ] Management responses drafted for known exceptions before the auditor finds them.
- [ ] Control owners briefed.
- [ ] Final tracker archived with the report and lessons learned recorded for next cycle.
