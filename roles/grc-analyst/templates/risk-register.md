---
template: risk-register
owner: <GRC lead role>
version: 1.0
last_reviewed: <YYYY-MM-DD>
next_review: <YYYY-MM-DD, max 90 days for high and critical entries>
classification: Internal
---

# Risk Register

Purpose: one system of record for information security risks, scored the same way every time, with a named owner and a decision for each.
Use when: recording a new risk, re-scoring after a change, preparing the quarterly risk committee, or answering an auditor asking for your risk assessment (NIST SP 800-53 RA-3, PM-9; ISO/IEC 27001:2022 clauses 6.1.2 and 8.2; SOC 2 CC3.1-CC3.4; HIPAA 164.308(a)(1)(ii)(A) and (B); PCI DSS 12.3.1).

> Keep the register in one tool (GRC platform, ticket project or a locked spreadsheet). This file defines the fields and the method. Every risk entry must be phrased as a risk, not as a missing control.

## 1. Scoring method

### 1.1 Likelihood (chance the risk event happens in the next 12 months)

| Score | Label | Anchor (pick the highest row that applies) |
|---|---|---|
| 1 | Rare | No known occurrence in our sector; would need several independent controls to fail. Under 5% per year. |
| 2 | Unlikely | Seen in the sector, not here. Strong controls in place and tested. 5-20%. |
| 3 | Possible | Happened here in last 3 years, or controls partly in place. 20-50%. |
| 4 | Likely | Happened here in last 12 months, or exploit is public and exposure exists. 50-80%. |
| 5 | Almost certain | Happening now or expected this year; active exploitation of exposed weakness. Over 80%. |

### 1.2 Impact (worst credible outcome, score the highest dimension)

| Score | Financial | Customers / data | Operations | Regulatory / legal | Reputation |
|---|---|---|---|---|---|
| 1 | < <currency> 10k | No customer data exposed | < 1 hour degradation, no customer impact | None | Internal only |
| 2 | 10k-100k | < 100 records, non-sensitive | < 4 hours on one non-critical service | Minor reporting obligation | Single customer complaint |
| 3 | 100k-1M | 100-10k records or any sensitive record | 4-24 hours on a critical service | Reportable to regulator, no penalty likely | Local or trade press |
| 4 | 1M-10M | 10k-1M records, or regulated data (PHI, PAN) | 1-5 days on critical service | Regulator investigation or contractual breach | National press, customer churn |
| 5 | > 10M | > 1M records or crown-jewel data | > 5 days, or loss of core platform | Fines, loss of licence or certification | Sustained national coverage, board-level fallout |

> Calibrate the money columns to your organisation once a year with finance. Write the calibration date in the front-matter.

### 1.3 Score and bands

`Score = Likelihood x Impact` (1-25). Score both **inherent** (no controls, or controls assumed failed) and **residual** (with current, tested controls). Target residual is what you expect after the treatment plan lands.

Suggested defaults, tune to your environment.

| Residual score | Band | Treatment deadline | Who may accept | Max acceptance length |
|---|---|---|---|---|
| 20-25 | Critical | Plan in 7 days | Executive committee | 6 months |
| 12-19 | High | Plan in 30 days | CISO and accountable business executive | 12 months |
| 6-11 | Medium | Next budget or planning cycle | CISO | 12 months |
| 1-5 | Low | None required | Risk owner | 24 months |

**Risk appetite statement (example):** residual risk above 11 is outside appetite and needs a funded treatment plan or a signed acceptance. Adjust with leadership, then write it here.

### 1.4 Treatment options

| Option | Meaning | Required record |
|---|---|---|
| Mitigate | Add or improve controls | POA&M items with dates ([poam.md](poam.md)) |
| Transfer | Insurance or contract shifts financial impact | Contract or policy reference; residual stays for non-financial impact |
| Avoid | Stop the activity | Decision record ([../../../shared/decision-record.md](../../../shared/decision-record.md)) |
| Accept | Carry the risk knowingly | Signed acceptance ([risk-acceptance.md](risk-acceptance.md)) |

### 1.5 Optional quantification for top risks

For the top 5 risks, add a range estimate so leadership can compare to spend:
`Annual loss estimate = event frequency per year (low / most likely / high) x loss per event (low / most likely / high)`. Report the most likely and the high case. Do not quantify the whole register; anchored scores are enough for ranking.

## 2. Register fields

| Field | Rule |
|---|---|
| Risk ID | R-<YYYY>-<nnn>, never reused |
| Title | Short, under 10 words |
| Risk statement | "Because of <cause>, <threat/event> may happen, leading to <impact>." |
| Zone | One of: Identity, Network, Data, Workload, Detection & Response, Governance, Delivery, AI Systems |
| Assets / services | Names from the asset inventory |
| Risk owner | Role title of a person with budget authority |
| Existing controls | Control IDs from your control library, with test status |
| Inherent L / I / score | Per 1.1-1.3 |
| Residual L / I / score | Per 1.1-1.3 |
| Treatment | Mitigate / Transfer / Avoid / Accept |
| Treatment plan link | POA&M IDs or acceptance ID |
| Target residual score and date | Expected score after treatment |
| Framework mapping | Optional: control IDs this risk relates to |
| Status | Open / In treatment / Accepted / Closed |
| Last reviewed | Date, and by whom (role) |
| Trend | Up / Flat / Down since last review |

## 3. Worked example

> Fictional company "Example Payments Ltd". All data is invented.

| Field | R-2026-014 | R-2026-022 | R-2026-031 |
|---|---|---|---|
| Title | Standing global admin accounts | Vendor support tool can read production database | LLM assistant may expose customer data |
| Risk statement | Because 9 engineers hold permanent Global Administrator rights, a phished admin session may give an attacker full tenant control, leading to data theft and multi-day outage. | Because the third-party support tool has a read replica connection to prod, a breach at the vendor may expose cardholder-adjacent data, leading to regulatory reporting and contract breach. | Because staff paste support tickets into an unapproved public AI chat tool, customer personal data may be retained by the provider, leading to privacy breach. |
| Zone | Identity | Data | AI Systems |
| Assets | Entra tenant, all M365 data | prod-db-replica-01, support-tool SaaS | Support ticket data |
| Risk owner | Head of IT Operations | VP Customer Support | VP Customer Support |
| Existing controls | IAM-03 MFA (effective), IAM-07 PIM (not deployed) | TPR-01 vendor review (done 2025, now overdue), DATA-04 column masking (partial) | POL-12 acceptable use (no AI clause) |
| Inherent L / I / score | 4 / 5 / 20 | 3 / 4 / 12 | 5 / 3 / 15 |
| Residual L / I / score | 3 / 5 / 15 (High) | 3 / 4 / 12 (High) | 4 / 3 / 12 (High) |
| Treatment | Mitigate | Mitigate | Mitigate |
| Treatment plan | POA-2026-040 deploy PIM with JIT activation, max 2 permanent break-glass | POA-2026-051 move vendor to masked view; vendor re-review | POA-2026-060 approved AI tool with no-training terms; block unapproved tools at proxy; policy update |
| Target residual / date | 2 / 5 / 10 by 2027-02-28 | 2 / 3 / 6 by 2027-03-31 | 2 / 3 / 6 by 2027-01-31 |
| Mapping | NIST AC-2, AC-6; ISO 8.2; SOC 2 CC6.3 | NIST SA-9; ISO 5.19, 5.22; SOC 2 CC9.2; PCI 12.8 | ISO 5.10, 5.34; NIST AI RMF Govern |
| Status | In treatment | In treatment | In treatment |
| Last reviewed | 2026-11-20, GRC Analyst + Head of IT Ops | 2026-11-20 | 2026-11-20 |
| Trend | Down | Flat | New |

### Heat map summary for the risk committee (residual)

| Impact \ Likelihood | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 5 | | | R-2026-014 | | |
| 4 | | | R-2026-022 | | |
| 3 | | | | R-2026-031 | |
| 2 | | | | | |
| 1 | | | | | |

## Done when

- [ ] Every risk statement follows cause / event / impact form.
- [ ] Every entry has a named owner role with budget authority, not a team.
- [ ] Inherent and residual scores use the anchor tables, with the reason recorded for any score of 4 or 5.
- [ ] Every residual score above appetite has a POA&M link or a signed acceptance.
- [ ] High and critical risks reviewed in the last 90 days.
- [ ] Money thresholds calibrated with finance in the last 12 months.
- [ ] Heat map and top 5 exported for the [executive risk brief](../../../shared/executive-risk-brief.md).
- [ ] Register version saved with date for audit evidence.
