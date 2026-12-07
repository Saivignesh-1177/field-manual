---
owner: <requesting-team-role>
version: 1.0
review_date: <yyyy-mm-dd>
exception_id: <EXC-yyyy-nnn>
status: <requested|approved|rejected|expired|closed>
expires: <yyyy-mm-dd>
---

# Security exception

Time-boxed, risk-owned permission to not meet a specific policy or standard requirement, with compensating controls and an exit plan.

Use when: a team cannot meet a control by its deadline, a vendor product cannot support a required setting, or a business need conflicts with a standard. Not for: permanent design choices (write a decision record and change the standard instead), or incidents (fix now, document later).

> Rules (terms, approval bands and reminder days are suggested defaults, tune to your environment)
> - Maximum term: 12 months for low/medium residual risk, 6 months for high, 90 days for critical. No auto-renew. Renewal needs a new request showing progress.
> - The approver must own the business risk (budget holder for the affected system), not the security team. Security recommends; the business accepts.
> - Approval level by residual risk score (1-25 scale): 1-7 security lead; 8-14 director of the owning business unit + CISO; 15+ executive + CISO, reported to risk committee.
> - Compensating controls must address the same threat as the missing control, and must be verified, not planned.
> - An expired exception is a policy violation. GRC tracks expiry; the owner gets reminders at 30 and 7 days.

## 1. Request
| Field | Value |
|---|---|
| Requirement not met (policy/standard section + control ID) | |
| Systems / assets in scope (be exact) | |
| Data classes involved | |
| Requested term | |
| Business reason | |
| Why the control cannot be met now | |
| What was tried | |

## 2. Risk analysis
| Item | Value |
|---|---|
| Threat the control addresses | |
| Exposure without the control | |
| Inherent risk (L x I = score) | |
| Compensating controls (each verified how) | |
| Residual risk (L x I = score) | |

## 3. Exit plan
| Milestone | Owner role | Date |
|---|---|---|

## 4. Conditions
> Things that void the exception early: scope growth, incident on the asset, missed milestone.

## 5. Decision
| Role | Recommend / Approve / Reject | Date | Notes |
|---|---|---|---|

---

## Worked example

```
exception_id: EXC-2026-019  status: approved  expires: 2027-03-31
```

**1. Request**
| Field | Value |
|---|---|
| Requirement | Identity Standard 4.2: phishing-resistant MFA for all interactive admin access (NIST SP 800-53 IA-2(1); ISO/IEC 27001:2022 Annex A 8.5) |
| Scope | 6 local admin accounts on lab measurement appliances `<asset-tag-range>`, network segment `<lab-vlan>` |
| Data | Internal test results, no regulated data |
| Term | 2026-10-01 to 2027-03-31 |
| Business reason | Appliance firmware supports only local username/password; vendor replacement funded next fiscal year |
| What was tried | Vendor confirmed no SAML/RADIUS support in current firmware (ticket `<vendor-case>`). Jump host with MFA tested and adopted as compensating control. |

**2. Risk analysis**
| Item | Value |
|---|---|
| Threat | Credential theft or guessing leads to appliance takeover and pivot into lab network |
| Exposure | Appliances reachable only from lab VLAN; no internet route |
| Inherent risk | L3 x I3 = 9 |
| Compensating controls | (a) Access only via jump host requiring phishing-resistant MFA, verified by firewall rule review 2026-09-25; (b) unique 24+ char passwords in PAM vault, rotated after each use, verified by vault report; (c) SOC alert on any login to appliances not from jump host IP, verified by test alert 2026-09-26 |
| Residual risk | L1 x I3 = 3 |

**3. Exit plan**
| Milestone | Owner | Date |
|---|---|---|
| Purchase order for SSO-capable replacement | Lab operations manager | 2026-12-15 |
| Replacement installed and SSO tested | Lab IT | 2027-02-28 |
| Old appliances decommissioned, exception closed | Lab IT + GRC | 2027-03-31 |

**4. Conditions.** Void if appliances get a route outside the lab VLAN, if any compensating alert fires without a matching ticket, or if the PO milestone slips by more than 30 days.

**5. Decision**
| Role | Decision | Date | Notes |
|---|---|---|---|
| iam-engineer | Recommend | 2026-09-27 | Compensating controls verified |
| Security lead | Approve | 2026-09-29 | Residual 3, within security lead authority |
| Lab operations director (risk owner) | Approve | 2026-09-30 | Accepts residual risk and owns exit plan |

## Done when
- [ ] Exact requirement and control ID cited; scope lists specific assets, not "all lab systems".
- [ ] Reason explains why it cannot be met, not only that it is inconvenient.
- [ ] Compensating controls address the same threat and each has a verification date and evidence.
- [ ] Residual risk scored on the 1-25 scale; approver level matches the score.
- [ ] Risk owner from the business approved, not only security.
- [ ] Expiry date within the maximum term; reminders scheduled at 30 and 7 days.
- [ ] Exit plan has dated milestones with owners.
- [ ] Logged in the exception register and linked to the risk register entry.
