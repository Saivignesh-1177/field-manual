---
template: tagging-and-cost-policy
owner: <cloud-platform-team> with <finops>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Tagging and cost policy

Purpose: define the required tags/labels, how they are enforced, and the cost rules (budgets, alerts, cleanup) that hang off them.

Use when: setting up a landing zone, onboarding a new team, or when the monthly bill has a line nobody owns.

> Instructions: keep the tag schema short. Every required tag must have a consumer (a report, a policy, an automation). If nothing reads a tag, drop it. Tag keys are lower-case kebab in all three clouds because GCP labels require lower case.

## 1. Required tags

| Key | Allowed values | Consumer | Security use |
|---|---|---|---|
| `owner` | team slug from the team registry | finding routing, cost report | who to page for a finding |
| `cost-centre` | finance code | showback | |
| `environment` | `prod`, `nonprod`, `sandbox` | policy scope, cleanup | prod gets stricter guardrails |
| `data-class` | `public`, `internal`, `confidential`, `restricted` | guardrails, DLP scope | drives encryption and network rules |
| `managed-by` | `terraform`, `bicep`, `manual` | drift report | `manual` in prod is a finding |

Optional: `app`, `expiry` (yyyy-mm-dd, required in sandbox), `tier` (1/2/3).

## 2. Enforcement

| Cloud | Mechanism | Mode |
|---|---|---|
| AWS | Tag policies (Organizations) for value format; SCP with `aws:RequestTag` condition to deny create without tags on chosen services | Tag policy: report then enforce; SCP: deny on new resources |
| Azure | Azure Policy `require a tag` (deny) on resource groups, `inherit a tag from the resource group` (modify) on resources | Deny on RG, modify on resources |
| GCP | Labels set by Terraform module; Org Policy custom constraints where supported; nightly Asset Inventory report | Report + fix in module |

> Do not deny tag-less creation on every resource type on day one. Some resource types and service-created resources cannot carry tags. Start with resource groups / accounts / projects and top-cost services.

## 3. Cost rules

*Numbers below are suggested defaults, tune to your environment.*

| Rule | Threshold | Action |
|---|---|---|
| Budget per account/subscription/project | set at vending | alerts at 50/80/100% forecast to owner channel |
| Anomaly detection | AWS Cost Anomaly Detection, Azure cost anomaly alerts, GCP budget forecast alerts | owner investigates within 2 business days |
| Sandbox expiry | `expiry` tag past | notify at -7 days, stop compute at 0, delete at +14 (⚠️ after owner notice) |
| Untagged spend | > 5% of monthly bill | platform team fixes top 20 by cost |
| Idle resources | unattached disks/IPs > 30 days, stopped VMs > 30 days | report to owner, delete after 14 days notice |
| Commitments | RIs / savings plans / CUDs | reviewed quarterly against 3-month usage |

## 4. Security tie-ins

- Resources missing `owner` cannot be routed for remediation; treat as a High finding.
- `data-class` of `confidential` or `restricted` must match the guardrail set on the account/subscription. A restricted resource in an internal-class subscription is a finding.
- Tags are not secrets storage. Never put keys, connection strings or personal data in tags; tags show in billing exports.

---

## Worked example (fictional)

Org: three clouds, 140 accounts/subscriptions/projects, 1.1M USD monthly.

- Untagged spend in month 1: 18%. Top 3 untagged: AWS EBS snapshots (no tag propagation), Azure managed disks created by AKS node pools, GCP BigQuery slots.
- Fix: enabled `CopyTagsToSnapshots` in the backup plans; AKS node pool tags set in the Terraform module so disks inherit; BigQuery reservation labelled at the admin project.
- Azure Policy assignment `require-owner-tag-rg` (deny) at the `landingzones` management group; `inherit-tags-from-rg` (modify) with remediation task run once for existing resources.
- AWS tag policy for `environment` with allowed values enforced for `ec2:instance` and `s3:bucket`.
- Month 3: untagged spend 4%. Sandbox expiry automation stopped 61 VMs, owners reclaimed 9, the rest deleted after notice. Savings 23k USD/month.

## Done when

- [ ] Tag schema published and linked from vending template
- [ ] Policy assignments deployed via code, IDs recorded
- [ ] Nightly compliance report delivered to each owner
- [ ] Budgets exist for 100% of accounts/subscriptions/projects
- [ ] Untagged spend under 5% for two consecutive months

Controls: NIST 800-53 CM-8 (inventory), PM-5, CM-6. CIS Azure 2.x/Policy recommendations; FinOps Foundation framework (allocation capability).
