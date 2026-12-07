---
template: cloud-account-vending-request
owner: <cloud-platform-team>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Cloud account / subscription / project vending request

Purpose: request a new AWS account, Azure subscription or GCP project so it lands in the right place with guardrails, network, logging and budget already attached.

Use when: a team needs a new isolated cloud boundary. Not for a new resource group or a new VPC inside an existing account.

> Instructions: the requester fills sections 1 to 4. The platform team fills 5 and 6. Submit as a PR to the vending repo (one YAML/tfvars file per request) with this file as the PR description. Nothing is created by hand.

## 1. Requester

| Field | Value |
|---|---|
| Requesting team | |
| Business owner (role, not name) | |
| Technical owner (role) | |
| Cost centre | |
| Ticket / PR | |

## 2. What and why

| Field | Value |
|---|---|
| Cloud | AWS / Azure / GCP |
| Environment | sandbox / dev / test / prod |
| Workload summary (one line) | |
| Why a new boundary (not an existing one)? | Blast radius / compliance scope / billing / quota |
| Expected lifetime | Permanent / until <date> |

## 3. Data and risk

> Data class drives the guardrail set and the OU / management group. If unsure, choose the higher class.

| Field | Value |
|---|---|
| Highest data class stored | public / internal / confidential / restricted |
| Personal data? | yes / no |
| Regulated scope? | none / PCI / HIPAA / other: |
| Internet-facing? | no / yes via approved ingress only |
| Needs connectivity to on-prem or other spokes? | no / yes: list |
| Criticality tier | 1 (RTO ≤ 1h) / 2 (≤ 8h) / 3 (≤ 72h) |

## 4. Sizing and budget

*Numbers below are suggested defaults, tune to your environment.*

| Field | Value |
|---|---|
| Regions | |
| IP space needed (number of /24 equivalents) | |
| Monthly budget (USD) | |
| Budget alert thresholds | 50% / 80% / 100% forecast |

## 5. Platform team: what gets attached

| Control | AWS | Azure | GCP | Done |
|---|---|---|---|---|
| Placement | OU: <ou> | Management group: <mg> | Folder: <folder> | [ ] |
| Guardrail set | SCP set <name> | Policy initiative <name> | Org policy set <name> | [ ] |
| Admin access | IAM Identity Center permission sets, groups only | PIM-eligible Owner/Contributor groups | Groups bound at folder/project, no user bindings | [ ] |
| Audit logs | Org trail covers account | Activity Log diag setting to central workspace | Org log sink covers project | [ ] |
| Threat detection | GuardDuty, Security Hub member | Defender for Cloud plans enabled | SCC enabled at org | [ ] |
| Network | Spoke VPC from IPAM, TGW attachment | Spoke VNet from IPAM, hub peering | Shared VPC service project or spoke VPC | [ ] |
| Default VPC/network | Deleted in all regions | n/a | Default network not created (`compute.skipDefaultNetworkCreation`) | [ ] |
| Budget | AWS Budgets alert | Consumption budget | Billing budget | [ ] |
| Required tags/labels | owner, cost-centre, environment, data-class | same | same | [ ] |
| Backup | Org backup policy applied (prod) | Backup policy assigned (prod) | Backup plan (prod) | [ ] |

## 6. Approval

| Role | Decision | Date |
|---|---|---|
| Cloud platform lead | approve / reject | |
| Security engineering (required for confidential/restricted or internet-facing) | approve / reject | |
| FinOps (required if budget > <threshold>) | approve / reject | |

---

## Worked example (fictional)

| Field | Value |
|---|---|
| Requesting team | Payments Analytics |
| Business owner | Head of Payments Analytics |
| Technical owner | Payments Analytics tech lead |
| Cost centre | CC-4410 |
| Cloud | AWS |
| Environment | prod |
| Workload summary | Nightly batch that aggregates settled transactions into a reporting warehouse |
| Why a new boundary | Card data scope must stay out of the shared analytics account (PCI) |
| Highest data class | restricted |
| Personal data | yes (masked PAN, customer ID) |
| Regulated scope | PCI |
| Internet-facing | no |
| Connectivity | Read-only to payments-core spoke (10.40.0.0/16) on 5432 via TGW |
| Criticality tier | 2 |
| Regions | eu-west-1 primary, eu-central-1 DR copy |
| IP space | 2 x /24 |
| Monthly budget | 3,500 USD |

Platform team decisions:
- Placed in OU `Workloads/Prod/PCI`; SCP set `pci-baseline` denies leaving the org, disabling CloudTrail, creating IAM users, and any region except eu-west-1 and eu-central-1.
- Allocated 10.62.4.0/23 from IPAM pool `prod-eu-west-1`.
- TGW route table `pci` only, so the spoke reaches payments-core and the inspection VPC, nothing else.
- Permission sets: `PaymentsAnalytics-ReadOnly` (standing), `PaymentsAnalytics-Admin` (requires approval, 4h session).
- Security engineering approved with one condition: S3 bucket for exports uses SSE-KMS with a CMK in this account and Object Lock in governance mode.

## Done when

- [ ] Account/subscription/project created by pipeline, not console
- [ ] Every row in section 5 ticked with evidence link (pipeline run, policy assignment ID)
- [ ] Requester can log in through SSO with the expected role and cannot create a public IP or IAM user
- [ ] Budget alert fires to the owning team's channel (send a test)
- [ ] Entry added to the account inventory with owner, tier, data class
- [ ] Network design record updated with the new CIDR

Controls: NIST 800-53 AC-2, AC-6, CM-2, CM-8, AU-2, SC-7. CIS AWS Foundations 1.x (IAM), 3.x (logging).
