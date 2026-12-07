---
title: Access request and approval record
owner: <iam-engineering-team>
version: 1.0
last_reviewed: <yyyy-mm-dd>
next_review: <yyyy-mm-dd, annual>
classification: internal
---

# Access request and approval record

Purpose: capture one access request with the business reason, the approvals, what was actually provisioned, and when it expires.
Use when: someone needs access that is not birthright, or a ticketing/IGA tool needs a field spec. Auditors sample these records.

> How to use: the requester fills section 1, approvers fill section 2 in order, the fulfiller fills section 3. If your IGA tool (Entra ID Governance access packages, Okta Identity Governance, SailPoint) captures these fields, use this as the field checklist instead of a separate document.
> Approval order is: manager, then entitlement owner, then security (T0/T1 or SoD override only). The requester can never approve their own request, and an approver cannot approve access for themselves.

Anchors: NIST SP 800-53 AC-2(1), AC-6, AC-5; ISO/IEC 27001:2022 A.5.15, A.5.18; SOC 2 CC6.2, CC6.3; PCI DSS 4.0.1 7.2.2, 7.2.3.

---

## 1. Request

| Field | Value |
|---|---|
| Request ID | |
| Date requested | |
| Requested for (identity) | `<upn>` or service identity ID |
| Requested by | (if different) |
| Catalogue entitlement IDs | from [role-entitlement-catalogue](role-entitlement-catalogue.md) |
| Tier | T0 / T1 / T2 |
| Business justification | > What work needs this, linked ticket or project. "Need access" is not a justification. |
| Duration requested | Default 90 days for T1, activation-only for T0, none for T2 unless catalogue says otherwise |
| SoD check result | Pass / Conflict with rule ID |
| Data class reached | |

## 2. Approvals

| Step | Approver role | Approver identity | Decision | Timestamp (UTC) | Comment |
|---|---|---|---|---|---|
| 1 | Manager | | Approve / Reject | | |
| 2 | Entitlement owner | | | | |
| 3 | Security (T0/T1 or SoD override) | | | | |

> SLA: each step 2 business days. Unanswered after 5 business days: request auto-closes as rejected and the requester is told why.

## 3. Fulfilment

| Field | Value |
|---|---|
| Provisioned by | automation job ID or engineer |
| Method | Access package / group add / SCIM / manual |
| Technical change | exact object, e.g. group object ID, permission set ARN |
| Provisioned at (UTC) | |
| Expiry date | |
| Verification | evidence the access works and nothing extra was granted |

## 4. Closure

- [ ] Requester confirmed access works.
- [ ] Expiry set in the system, not only on this form.
- [ ] If SoD override: [security exception](../../../shared/security-exception.md) ID recorded.

---

## Worked example (fictional)

### 1. Request

| Field | Value |
|---|---|
| Request ID | AR-2026-04417 |
| Date requested | 2026-11-03 |
| Requested for | `user@contoso.example` |
| Catalogue entitlement IDs | E-040 (`PlatformOperator` on prod OU) |
| Tier | T1 |
| Business justification | Joining on-call rotation for payments platform from 2026-11-10; needs to restart ECS services and read CloudWatch in prod. Ticket PLAT-2291. |
| Duration requested | 90 days (rotation reviewed quarterly) |
| SoD check result | Pass (SOD-04 is Medium and allowed with two-person rule; requester is not a CI approver) |
| Data class reached | Confidential |

### 2. Approvals

| Step | Approver role | Approver | Decision | Timestamp | Comment |
|---|---|---|---|---|---|
| 1 | Manager | `manager@contoso.example` | Approve | 2026-11-03 14:12Z | On rotation from 10 Nov |
| 2 | Entitlement owner | `platform-lead@contoso.example` | Approve | 2026-11-04 09:40Z | |
| 3 | Security | `iam-oncall@contoso.example` | Approve | 2026-11-04 11:05Z | T1, 90-day expiry confirmed |

### 3. Fulfilment

| Field | Value |
|---|---|
| Provisioned by | Entra access package `ap-platform-operator` (auto on final approval) |
| Method | Access package adds user to group `rol-eng-platform-operator`, which is assigned to permission set in AWS Identity Center via SCIM |
| Technical change | Group `rol-eng-platform-operator` (<group-object-id>); permission set `arn:aws:sso:::permissionSet/<instance-id>/<ps-id>` |
| Provisioned at | 2026-11-04 11:06Z (Entra), 2026-11-04 11:46Z (SCIM sync to AWS) |
| Expiry date | 2027-02-02 (access package policy) |
| Verification | User signed in to AWS access portal, assumed `PlatformOperator` in `<account-id>`; `iam:CreateUser` returned AccessDenied as expected |

---

## Done when

- [ ] Justification names the work, not the tool.
- [ ] All required approvals recorded by people other than the requester, with timestamps.
- [ ] SoD check ran and result recorded.
- [ ] Expiry enforced by the system.
- [ ] Fulfilment evidence shows exactly the catalogue entitlement, nothing broader.
- [ ] Record retained for the audit period (typically 1 year minimum; PCI and SOX scopes often longer, confirm with GRC).
