---
template: cloud-security-baseline-review
owner: <cloud-security-team>
version: 1.2
review_date: <yyyy-mm-dd, 12 months from last edit>
---

# Cloud security baseline review

Record of a point-in-time review of one landing zone (Azure management group, AWS OU, or M365 tenant) against the house baseline.
Use when: quarterly per landing zone, before a new landing zone goes live, or after a major incident in that environment.

> How to use: copy this file to `reviews/<yyyy-qN>-<landing-zone>.md`. Fill every row. "N/A" needs a reason. Each "Fail" needs a finding ID and an owner. Attach command output or exports in an `evidence/` folder next to the review and reference the file name.

## 1. Scope

| Field | Value |
|---|---|
| Landing zone | <name> |
| Cloud / scope IDs | <Azure MG id / AWS OU id / tenant id> |
| Subscriptions / accounts in scope | <count> (list in evidence/scope.csv) |
| Data classification ceiling | <public / internal / confidential / restricted> |
| Reviewer | <role> |
| Review window | <start> to <end> |
| Baseline version | <house baseline vX.Y>, mapped to MCSB v1, CIS Azure <ver>, CIS AWS <ver>, AWS FSBP |

## 2. Checks

> Result values: Pass / Fail / Partial / N/A. "How verified" names the command, query or export. Keep it reproducible.
> Age and count thresholds in the checks (for example 90 days, 15 days) are a suggested default, tune to your environment.

### Identity
| # | Check | Ref | Result | How verified | Finding |
|---|---|---|---|---|---|
| I1 | No standing Owner / UAA / Global Admin outside break-glass | AC-6(5), MCSB PA-1 | | | |
| I2 | Break-glass accounts: 2, phishing-resistant MFA, sign-in alert tested this quarter | AC-2(1) | | | |
| I3 | No IAM users with console password; no root access keys | CIS AWS sec. 1, FSBP IAM.4 | | | |
| I4 | Access keys / app secrets older than 90 days: 0 | IA-5(1), FSBP IAM.3 | | | |
| I5 | CI/CD uses OIDC federation, no stored cloud keys | IA-5, SR-3 | | | |
| I6 | Legacy auth blocked; admins require phishing-resistant MFA | IA-2(1), IA-2(2) | | | |

### Network
| # | Check | Ref | Result | How verified | Finding |
|---|---|---|---|---|---|
| N1 | No 22/3389 from internet | SC-7, MCSB NS-1 | | | |
| N2 | PaaS data services private endpoint or service firewall | SC-7(4), MCSB NS-2 | | | |
| N3 | Flow logs and DNS logs enabled and retained | AU-12 | | | |
| N4 | Egress through inspected path for restricted workloads | SC-7(5) | | | |

### Data
| # | Check | Ref | Result | How verified | Finding |
|---|---|---|---|---|---|
| D1 | Public blob access disabled / S3 BPA on at account level | AC-3, FSBP S3.1 | | | |
| D2 | CMK where classification requires; rotation enabled | SC-12, FSBP KMS.4, MCSB DP-6 | | | |
| D3 | Key Vault purge protection and RBAC mode | SC-12 | | | |
| D4 | Backups immutable / vault lock for restricted data | CP-9 | | | |

### Workload
| # | Check | Ref | Result | How verified | Finding |
|---|---|---|---|---|---|
| W1 | Defender plans / Inspector / GuardDuty enabled per baseline | SI-4, RA-5 | | | |
| W2 | IMDSv2 required on all EC2 | CM-6 | | | |
| W3 | AKS/EKS private API or restricted CIDRs, local accounts disabled | AC-17, CM-7 | | | |
| W4 | Critical vulns older than 15 days on internet-facing workloads: 0 | SI-2 | | | |

### Detection & Response
| # | Check | Ref | Result | How verified | Finding |
|---|---|---|---|---|---|
| R1 | Org CloudTrail / activity log export / Entra logs reach SIEM | AU-2, AU-6 | | | |
| R2 | Log tampering denied by SCP / policy and alerted | AU-9, ATT&CK T1562.008 | | | |
| R3 | Runbooks for leaked key and public storage rehearsed in last 12 months | IR-3 | | | |

### Governance
| # | Check | Ref | Result | How verified | Finding |
|---|---|---|---|---|---|
| G1 | Every subscription / account has owner and data-class tags | CM-8 | | | |
| G2 | No expired exceptions | CA-5, RA-7 | | | |
| G3 | Policy / SCP assignment covers 100% of scope | CA-7 | | | |

### Delivery
| # | Check | Ref | Result | How verified | Finding |
|---|---|---|---|---|---|
| P1 | IaC scanned in PR (checkov / trivy) with blocking on high | SA-11 | | | |
| P2 | Guardrail code reviewed by 2 people, plan attached | CM-3, CM-5 | | | |

### AI Systems
| # | Check | Ref | Result | How verified | Finding |
|---|---|---|---|---|---|
| A1 | AI services: local auth disabled, private networking | IA-2, SC-7 | | | |
| A2 | Allowed models / regions enforced by policy | CM-7 | | | |

## 3. Summary
| Result | Count |
|---|---|
| Pass | |
| Partial | |
| Fail | |
| N/A | |

Top 3 risks (plain language, one line each):
1.
2.
3.

## Worked example (fictional)

Scope: landing zone `lz-payments-prod`, Azure MG `mg-payments-prod` (6 subscriptions) and AWS OU `ou-ab12-payprod` (4 accounts). Classification ceiling: restricted. Window 2026-10-01 to 2026-10-10.

| # | Result | How verified | Finding |
|---|---|---|---|
| I1 | Fail | `az role assignment list --all` export `evidence/rbac.csv`: 3 active Owner at subscription scope (2 humans, 1 SP `sp-deploy-legacy`) | CSF-0412, owner platform lead, due 2026-10-24 |
| I4 | Fail | `cred-report.csv`: 2 IAM users with keys 211 and 340 days old in account `<account-id>` | CSF-0413, due 2026-10-17 |
| N1 | Pass | Resource Graph NSG query returned 0 rows; `describe-security-groups` 0.0.0.0/0 only on ALB SGs port 443 | |
| D1 | Partial | Azure policy deny on public blob assigned; AWS account `<account-id>` BPA account-level off, buckets individually on | CSF-0414 |
| D2 | Pass | `get-key-rotation-status` true for 14/14 CMKs | |
| R2 | Pass | SCP `deny-log-tamper` attached at OU; test `StopLogging` in sandbox returned AccessDenied | |
| G2 | Fail | 1 exception EXC-2026-031 expired 2026-09-30 | renew or close by 2026-10-17 |
| A1 | Pass | Azure OpenAI `disableLocalAuth=true`, private endpoint only | |

Summary: Pass 22 / Partial 3 / Fail 4 / N/A 1.
Top risks: (1) standing Owner on prod subscriptions; (2) two aged IAM user keys with S3 write; (3) S3 BPA off at account level leaves new buckets exposed until bucket BPA is set.

## Done when
- [ ] Every check has a result and a reproducible "how verified"
- [ ] Every Fail / Partial has a finding ID, owner and due date in the tracker
- [ ] Evidence folder contains raw exports with date in the file name
- [ ] Summary and top 3 risks sent to the landing-zone owner and GRC
- [ ] Next review date set in the cadence calendar
