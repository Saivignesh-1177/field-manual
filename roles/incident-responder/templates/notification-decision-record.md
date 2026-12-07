---
title: Notification Decision Record
role: incident-responder
type: template
version: 1.0
owner: <privacy-counsel-or-ir-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Notification Decision Record

Captures the facts, the obligations counsel identified, and the decision on whether to notify regulators, customers or partners.

Use when: an incident may involve personal data, regulated data, customer data, or a contractual notice duty. Open it as soon as that is possible, because some deadlines are measured in hours from awareness.

> **This is not legal advice and IR does not make this decision.** IR fills the facts section. Counsel identifies which laws, regulations and contracts apply and their deadlines, and decides together with the accountable executive. Do not put legal conclusions in IR's words. Keep this record under the handling counsel specifies (it may be privileged). Revisit the record whenever scoping facts change.

## Template

**Case ID:** <case-id>
**Record opened (UTC):** <time>
**Awareness time (UTC), as determined by counsel:** <time>

### Section A: Facts (filled by IR)

| Question | Answer | Confidence | Source |
|---|---|---|---|
| What systems were affected? | | | |
| What data types were in those systems? | | | |
| Was data accessed, exfiltrated, altered, encrypted or deleted? | | | |
| Approximate records and data subjects affected | | | |
| Jurisdictions of affected data subjects (as known) | | | |
| Customers or partners whose data is involved | | | |
| Was the data encrypted at rest with keys the attacker did not obtain? | | | |
| Is the attacker's access contained? Since when? | | | |
| Ongoing risk to data subjects (for example credential reuse) | | | |

### Section B: Obligations (filled by counsel)

| Obligation source (law, regulation, contract) | Applies? | Trigger | Deadline | Recipient | Notes |
|---|---|---|---|---|---|
| | | | | | |

### Section C: Decision (counsel and accountable executive)

| Recipient | Notify? | Rationale | Decided by (role) | Decided at (UTC) | Sent at (UTC) |
|---|---|---|---|---|---|
| | | | | | |

### Section D: Changes

| UTC | What changed in the facts | Effect on decision | Reviewed by |
|---|---|---|---|
| | | | |

## Worked example

**Case ID:** IR-2026-0412
**Record opened:** 2026-12-03 14:50 UTC
**Awareness time:** set by counsel in Section B notes

### Section A: Facts

| Question | Answer | Confidence | Source |
|---|---|---|---|
| Systems affected | AWS account 111122223333 (CI and build artifacts), IAM users `ci-deployer`, `svc-backup2` | Confirmed | Timeline IR-2026-0412 |
| Data types present | Build artifacts, container images; one S3 bucket `exampleco-build-cache` holds no personal data per data inventory | Confirmed | Data inventory entry DS-0231 |
| Data accessed? | No S3 GetObject by attacker principals in data event logs for full window | Confirmed | E-006 |
| Records affected | 0 known | Confirmed | E-006 |
| Jurisdictions | Not applicable, no personal data accessed | Confirmed | |
| Customers involved | None | Confirmed | |
| Encryption | SSE-KMS; attacker principals had no kms:Decrypt grant | Confirmed | IAM policy review |
| Containment | Contained 2026-12-03 14:41 UTC | Confirmed | Timeline |
| Ongoing risk | None to data subjects; cost exposure only | Likely | |

### Section B: Obligations (counsel)

| Source | Applies? | Notes |
|---|---|---|
| Data protection law, applicable jurisdictions | Counsel: not triggered, no personal data involved | |
| Customer contracts with security incident clauses | Counsel: reviewed top contracts, not triggered | |
| Cloud provider abuse report | Operational, not legal | Filed with AWS support |

### Section C: Decision

| Recipient | Notify? | Rationale | Decided by | Decided at |
|---|---|---|---|---|
| Regulators | No | No personal data accessed (counsel) | Privacy counsel with CISO | 2026-12-04 10:00 |
| Customers | No | No customer data or service impact | Privacy counsel with CTO | 2026-12-04 10:00 |
| Cyber insurer | Yes, notice of circumstances | Policy condition, counsel recommendation | CISO | 2026-12-04 11:00 |

## Done when

- [ ] Section A completed by IR with a source for every answer
- [ ] Section B completed by counsel, not by IR
- [ ] Every recipient in Section C has a decision, a decider role and a time
- [ ] Any notice that was sent has its sent time recorded
- [ ] Section D updated after every change in scoping facts
- [ ] Record stored with the handling counsel specified
