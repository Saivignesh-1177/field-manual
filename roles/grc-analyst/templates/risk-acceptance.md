---
template: risk-acceptance
owner: <GRC lead role>
version: 1.0
last_reviewed: <YYYY-MM-DD>
next_review: <YYYY-MM-DD>
classification: Internal
---

# Risk Acceptance

Purpose: a signed, time-boxed record that an accountable leader chose to carry a specific risk, knowing the options and the cost.
Use when: a risk in the register stays above appetite and the business decides not to fund (or not yet to fund) further treatment. For a single system that cannot meet one policy requirement, use a [security exception](../../../shared/security-exception.md) instead.

> Rules: the approver must match the authority table in [risk-register.md](risk-register.md) section 1.3. Acceptances expire; nothing is accepted "permanently". The GRC analyst prepares the record and states facts; the GRC analyst never approves.

## 1. Header

| Field | Value |
|---|---|
| Acceptance ID | RA-<YYYY>-<nnn> |
| Linked risk ID | R-<YYYY>-<nnn> |
| Requested by (role) | <role> |
| Risk owner (role) | <role> |
| Approver (role) | <role per authority table> |
| Start date | <YYYY-MM-DD> |
| Expiry date | <YYYY-MM-DD> (max per band) |
| Review checkpoint | <YYYY-MM-DD> (mid-point) |

## 2. The risk

> Paste the risk statement from the register. Add the current residual score and the facts behind it. No adjectives, only facts.

## 3. Options considered

| Option | Cost (money, time, people) | Residual score after | Why not chosen |
|---|---|---|---|
| <option> | | | |

## 4. Conditions of acceptance

> List what must stay true for this acceptance to remain valid. Breach of any condition ends the acceptance early and returns the risk to the committee.

- <compensating control and its owner>
- <monitoring signal and threshold>
- <trigger that voids the acceptance, for example a public exploit or an incident>

## 5. Statement

> The approver writes or confirms this paragraph in their own words.

"I understand the risk described above, the options available and their cost. I accept the residual risk until <expiry date> under the conditions listed. I will be informed if any condition is breached."

| Role | Decision | Date | Signature / approval record |
|---|---|---|---|
| Risk owner | Agree | | |
| Approver | Accept / Reject | | |
| CISO (if not approver) | Informed / Objection noted | | |

## Worked example

> Fictional data.

| Field | Value |
|---|---|
| Acceptance ID | RA-2026-007 |
| Linked risk ID | R-2026-019 |
| Requested by | Director of Platform Engineering |
| Risk owner | Director of Platform Engineering |
| Approver | CISO and VP Engineering (High band) |
| Start date | 2026-12-01 |
| Expiry date | 2027-05-31 |
| Review checkpoint | 2027-03-01 |

**Risk:** Because the legacy billing batch server runs an operating system that left vendor support in 2026-10, new vulnerabilities will not be patched, and an attacker on the internal network may compromise it, leading to tampering with invoice files for roughly 4,000 business customers. Residual: L3 x I4 = 12 (High).

**Options considered:**

| Option | Cost | Residual after | Why not chosen |
|---|---|---|---|
| Migrate batch job to container platform now | 3 engineers x 10 weeks, delays Q1 product launch | 4 | Planned for Q2 2027 instead (POA-2026-072) |
| Buy extended support | <currency> 48k per year, 6-week procurement | 6 | Vendor offers it only for 3-year term; spend not justified for 6 months |
| Isolate and monitor (chosen with acceptance) | 2 engineer-days | 9 | Chosen as interim |

**Conditions:**
- Host moved to an isolated subnet; only the scheduler host and the backup service can reach it (owner: Network Engineering, evidence: security group export dated 2026-11-28).
- EDR agent stays installed and reporting; SOC alert if it stops reporting for 1 hour.
- Integrity hash check on invoice output files before upload, alert on mismatch.
- Acceptance voids if a remotely exploitable vulnerability with public exploit code is published for the OS or any service listening on the host.

**Decision:** Accepted by CISO and VP Engineering on 2026-11-30. Recorded in ticket GRC-1184.

## Done when

- [ ] Linked risk ID exists and the register shows status "Accepted" with this ID.
- [ ] Approver authority matches the residual band.
- [ ] Expiry date is within the maximum for the band.
- [ ] At least two options with costs were considered.
- [ ] Conditions are specific, owned and monitorable.
- [ ] Approval is recorded in a system with a timestamp (ticket, e-signature, GRC tool), not only in chat.
- [ ] Review checkpoint and expiry are in the GRC calendar.
- [ ] Linked POA&M exists if a longer-term fix is planned.
