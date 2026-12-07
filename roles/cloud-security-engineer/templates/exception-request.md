---
template: exception-request
owner: <cloud-security-team>
version: 1.1
review_date: <yyyy-mm-dd>
---

# Security exception request

Time-boxed, risk-owned deviation from a guardrail, baseline check or standard.
Use when: a team cannot meet a control by its due date and wants to run with the gap, or needs a policy exemption to deploy.

> Rules: maximum 180 days; the approver is the business risk owner, not security; security recommends. An expired exception is an open finding. Renewal needs new evidence that the gap is still being worked. Azure policy exemptions and AWS SCP carve-outs must carry the exception ID in their name or tag and an expiry.

## 1. Request
| Field | Value |
|---|---|
| Exception ID | EXC-<yyyy>-<nnn> |
| Requesting team | |
| Control / guardrail | <GR-id, baseline check, NIST / CIS / FSBP ID> |
| Resources in scope | <resource IDs or tag selector> |
| Requested duration | <start> to <end> (max 180 d: suggested default, tune to your environment) |
| Related finding | <TRI / CSF / SAR id> |

## 2. Justification
> Why the control cannot be met now. Business reason, technical blocker, dates of the real fix.

## 3. Risk analysis
| Item | Value |
|---|---|
| What could happen | |
| Likelihood (1-5) | |
| Impact (1-5) | |
| Inherent risk (L x I) | |
| Compensating controls | |
| Residual risk (after compensating) | |

> Compensating controls must be checkable. "Team will be careful" is not a control. Examples: IP allow list, alert rule ID, extra logging, network isolation, reduced data.

## 4. Remediation plan
| Milestone | Date | Owner |
|---|---|---|

## 5. Implementation
> How the exemption is applied technically, and how it expires.
```bash
# Azure policy exemption with expiry (example)
az policy exemption create --name EXC-<yyyy>-<nnn> --policy-assignment <assignment-id> --exemption-category Waiver --scope <resource-id> --expires-on <yyyy-mm-ddT00:00:00Z> --description "<link to this record>"
```

## 6. Decision
| Step | Role | Decision | Date |
|---|---|---|---|
| Security recommendation | Cloud security engineer | Approve / Reject / Approve with conditions | |
| Risk owner | <business owner role> | | |
| GRC registered | GRC analyst | | |

## Worked example (fictional)

| Field | Value |
|---|---|
| Exception ID | EXC-2026-044 |
| Requesting team | Data platform |
| Control | GR-009 deny storage accounts with `allowSharedKeyAccess=true`; NIST IA-5, MCSB IM-1 |
| Resources | `/subscriptions/<subscription-id>/resourceGroups/rg-etl-prod/providers/Microsoft.Storage/storageAccounts/stetlprod01` |
| Duration | 2026-11-01 to 2027-02-28 |
| Related finding | TRI-2026-071 |

Justification: a vendor ETL appliance (version 7.2) only supports shared key auth. Vendor release 8.0 with Entra auth ships 2027-01; upgrade and test take 6 weeks.

| Item | Value |
|---|---|
| What could happen | Leaked account key grants full data plane access to the ETL landing data (internal class) |
| Likelihood | 2 |
| Impact | 3 |
| Inherent risk | 6 |
| Compensating controls | Storage firewall allows only appliance subnet; key stored in Key Vault, rotated every 30 days by automation (`rotate-stetl` runbook); Sentinel rule `STG-017` alerts on SharedKey auth from any IP outside subnet; account holds only 7 days of staging data |
| Residual risk | 2 |

Remediation: vendor upgrade in test 2027-01-15, prod 2027-02-15, disable shared key 2027-02-20 (data platform team).

Implementation: policy exemption `EXC-2026-044` created with `--expires-on 2027-02-28T00:00:00Z`.

Decision: security approve with conditions (monthly evidence of rotation); risk owner (head of data platform role) approved 2026-10-30; registered by GRC.

## Done when
- [ ] Duration 180 days or less with a hard end date
- [ ] Compensating controls are specific and verifiable
- [ ] Remediation milestones have dates and an owner team
- [ ] Technical exemption carries the exception ID and expiry
- [ ] Risk owner decision recorded; GRC register updated
- [ ] Reminder set 30 days before expiry
