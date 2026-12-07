---
title: Role and entitlement catalogue
owner: <iam-engineering-team>
version: 1.0
last_reviewed: <yyyy-mm-dd>
next_review: <yyyy-mm-dd, quarterly>
classification: internal
---

# Role and entitlement catalogue

Purpose: one list of every business role, what it grants, who owns it, and which combinations are forbidden.
Use when: designing RBAC, answering "what does role X get", building access packages, or preparing access review scope.

> How to use: one row per role in section 2, one row per entitlement in section 3. A role is a bundle of entitlements with a business owner. An entitlement is the smallest grantable thing (a group, an app role, an AWS permission set, a database role). Every role and entitlement must have a named owning team, not a person.
> Keep the catalogue in version control next to the IaC that implements it. If a role exists in the IdP but not here, it is an orphan and gets reviewed.

Anchors: NIST SP 800-53 AC-2, AC-3, AC-5, AC-6; ISO/IEC 27001:2022 A.5.3, A.5.15, A.5.18; SOC 2 CC6.1, CC6.3; PCI DSS 4.0.1 7.2.1, 7.2.2.

---

## 1. Design rules

| Rule | Detail |
|---|---|
| Birthright vs requestable | Birthright roles are assigned automatically from HR attributes (department, job code, location). Everything else is requestable with approval. |
| Role size | A role with more than ~25 entitlements, or fewer than 2 holders after 6 months, gets reviewed for split or merge. |
| Naming | `<domain>-<function>-<level>` e.g. `fin-ap-clerk`, `eng-platform-operator`. Group names mirror the role: `rol-fin-ap-clerk`. |
| Privilege tier | T0 = can control identity or all of cloud (Global Admin, AWS org management, Okta super admin). T1 = admin on a workload or data store. T2 = standard user access. T0/T1 follow the [privileged access standard](privileged-access-standard.md). |
| Data class | Tag each entitlement with the highest data class it reaches: Public, Internal, Confidential, Restricted. |
| Expiry | Requestable T1 entitlements default to 90-day expiry; T0 is eligible-only, never permanent (except break-glass). |
| SoD | Forbidden combinations live in section 4 and are checked at request time and at review time. |

## 2. Roles

> Fill one row per role. "Holders" is a count, refreshed monthly by script.

| Role ID | Role name | Type | Tier | Business owner (team) | Assignment rule or approver | Entitlements (IDs) | Max data class | Review cadence | Holders |
|---|---|---|---|---|---|---|---|---|---|
| | | Birthright / Requestable | T0/T1/T2 | | | | | Q / S / A | |

## 3. Entitlements

| Ent ID | System | Technical object | Grants (plain words) | Tier | Data class | Owner (team) | Provisioning | Local account possible? | Expiry default |
|---|---|---|---|---|---|---|---|---|---|
| | | group / app role / permission set / DB role | | | | | SCIM / group push / manual ticket | Y/N | |

## 4. Separation of duties (SoD) rules

| Rule ID | Entitlement A | Entitlement B | Risk if combined | Severity | Treatment |
|---|---|---|---|---|---|
| | | | | High / Med / Low | Block / Approve with compensating control |

---

## Worked example (fictional: Example Corp, finance and platform)

### Roles

| Role ID | Role name | Type | Tier | Business owner | Assignment rule or approver | Entitlements | Max data class | Review | Holders |
|---|---|---|---|---|---|---|---|---|---|
| R-001 | all-staff | Birthright | T2 | IT operations | `employeeType eq "Employee"` | E-001, E-002 | Internal | A | 812 |
| R-014 | fin-ap-clerk | Birthright | T2 | Finance ops | `department eq "Finance" and jobCode eq "AP1"` | E-020, E-021 | Confidential | Q | 9 |
| R-015 | fin-ap-approver | Requestable | T2 | Finance ops | Finance controller approves | E-022 | Confidential | Q | 3 |
| R-030 | eng-platform-operator | Requestable | T1 | Platform eng | Platform lead approves; 90-day expiry | E-040, E-041 | Confidential | Q | 14 |
| R-031 | eng-platform-admin | Requestable (PIM eligible) | T0 | Platform eng | Platform lead + security approve; activation 4 h max | E-042 | Restricted | Q | 4 |

### Entitlements

| Ent ID | System | Technical object | Grants | Tier | Data class | Owner | Provisioning | Local acct? | Expiry |
|---|---|---|---|---|---|---|---|---|---|
| E-001 | Entra ID | group `rol-all-staff` | M365 E5 licence, intranet | T2 | Internal | IT ops | Dynamic group | N | none |
| E-002 | Okta | group `okta-all-staff` | HR portal, expense app SSO | T2 | Internal | IT ops | Group push | N | none |
| E-020 | ERP (SaaS) | app role `AP_Clerk` | Enter and edit vendor invoices | T2 | Confidential | Finance ops | SCIM | Y (ERP local admin) | none |
| E-021 | SharePoint | group `sp-finance-ap` | AP working folders | T2 | Confidential | Finance ops | Dynamic group | N | none |
| E-022 | ERP (SaaS) | app role `AP_Approver` | Approve invoices for payment | T2 | Confidential | Finance ops | SCIM | Y | 365 d |
| E-023 | ERP (SaaS) | app role `Vendor_Master_Edit` | Create or change vendor bank details | T2 | Confidential | Finance ops | Manual ticket | Y | 90 d |
| E-040 | AWS Identity Center | permission set `PlatformOperator` on prod OU | Read all, restart services, no IAM writes | T1 | Confidential | Platform eng | Group assignment | N | 90 d |
| E-041 | Azure | `Contributor` on `rg-platform-prod` | Manage platform resources | T1 | Confidential | Platform eng | PIM for Groups | N | 90 d |
| E-042 | Entra ID | PIM eligible `Privileged Role Administrator` | Assign directory roles | T0 | Restricted | Security eng | PIM eligibility | N | 180 d eligibility |

### SoD rules

| Rule | A | B | Risk | Severity | Treatment |
|---|---|---|---|---|---|
| SOD-01 | E-020 AP_Clerk | E-022 AP_Approver | Enter and approve own invoice | High | Block |
| SOD-02 | E-023 Vendor_Master_Edit | E-022 AP_Approver | Change bank details then approve payment | High | Block |
| SOD-03 | E-042 Privileged Role Admin | Approver of PIM requests for same role | Self-approval of T0 | High | Block in PIM settings (approver group excludes eligible members) |
| SOD-04 | E-040 PlatformOperator | Prod deploy approver in CI | Deploy and approve own change | Medium | Allowed with two-person rule in CI and monthly log review |

---

## Done when

- [ ] Every role and entitlement has an owning team, tier, and data class.
- [ ] Every group in the IdP that grants access maps to an entitlement row, or is flagged for removal.
- [ ] Birthright rules are written as the actual attribute expression used by the dynamic group or provisioning rule.
- [ ] "Local account possible" is filled for every SaaS app (drives the leaver checklist).
- [ ] SoD rules are enforced at request time (IGA policy or approval workflow) and tested at review time.
- [ ] Holder counts refreshed by script, not by hand.
- [ ] Catalogue version and review date updated; change recorded via [change request](../../../shared/change-request.md).
