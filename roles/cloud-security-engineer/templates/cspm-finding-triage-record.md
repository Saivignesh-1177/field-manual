---
template: cspm-finding-triage-record
owner: <cloud-security-team>
version: 1.0
review_date: <yyyy-mm-dd>
---

# CSPM finding triage record

Record that turns one Defender for Cloud recommendation or Security Hub finding (or a group of them with one root cause) into a decision and an owner.
Use when: a critical or high finding is new, a finding breaches SLA, or a finding class needs a decision (fix, accept, suppress, false positive).

> Triage the root cause, not each resource. If 140 storage accounts fail the same check because one Terraform module sets it wrong, write one record and fix the module.

## 1. Finding
| Field | Value |
|---|---|
| Record ID | TRI-<yyyy>-<nnn> |
| Source | Defender for Cloud / Security Hub CSPM / GuardDuty / Access Analyzer / Prowler |
| Check ID | <recommendation name or FSBP control ID e.g. S3.8> |
| Severity (tool) | |
| Affected resources | <count>, export in evidence/<file> |
| First seen | |
| Control refs | <NIST, CIS, MCSB, FSBP> |

## 2. Context scoring
> Adjust tool severity with context. Score each 0-2, sum gives effective priority.

| Factor | 0 | 1 | 2 | Score |
|---|---|---|---|---|
| Exposure | Private only | Reachable from internal networks | Internet reachable | |
| Data class | Public / test | Internal | Confidential / restricted | |
| Exploitability | Theoretical | Needs credentials | Unauthenticated or known exploited | |
| Blast radius | Single resource | Workload | Account / subscription / tenant | |

Effective priority: 0-2 low · 3-4 medium · 5-6 high · 7-8 critical.

## 3. Decision
| Decision | Use when |
|---|---|
| Fix | Real risk, fix is feasible within SLA |
| Fix at source | Same misconfiguration from shared module / policy gap; fix upstream and add a guardrail |
| Risk accept | Real but owner accepts with compensating control: needs [exception request](exception-request.md) |
| Suppress (not applicable) | Check does not apply to this resource by design; document why |
| False positive | Tool is wrong; raise with vendor and suppress with link |

Chosen decision:
Root cause:
Owner (team, not person):
Due date (from SLA):
Suppression rule or exception ID (if any):

## 4. Verification
> How you will prove it is fixed: re-run query, rescan time, policy compliance state.

## Worked example (fictional)

| Field | Value |
|---|---|
| Record ID | TRI-2026-088 |
| Source | Security Hub CSPM |
| Check ID | FSBP S3.1 (account-level Block Public Access) |
| Severity (tool) | Medium |
| Affected resources | 5 accounts holding 37 buckets (evidence/s3-1-2026-11-03.json) |
| First seen | 2026-10-28 |
| Control refs | NIST AC-3, SC-7; CIS AWS section 2 |

Scoring: Exposure 1 (no bucket policy grants public, but nothing stops one being added), Data class 2 (3 buckets tagged `data-class=confidential`), Exploitability 0, Blast radius 1. Total 4, medium.

Decision: Fix at source. Root cause: account vending pipeline created 5 new accounts on 2026-10-27 without running the `s3-account-bpa` step after a refactor. Owner: platform team. Due 2026-11-30. Guardrail follow-up: add declarative check in vending pipeline and an SCP denying `s3:PutAccountPublicAccessBlock` for non-admin roles.

Verification: `aws s3control get-public-access-block --account-id <account-id>` all four flags true for the 5 accounts; Security Hub S3.1 shows PASSED for all 5 accounts after next evaluation; vending pipeline test creates a sandbox account with BPA on.

## Done when
- [ ] Root cause stated (not "resource misconfigured")
- [ ] Effective priority scored and decision recorded
- [ ] Owner is a team with a ticket and due date
- [ ] Suppressions carry a reason and review date
- [ ] Verification step run and result recorded
- [ ] Guardrail follow-up raised if the class can recur
