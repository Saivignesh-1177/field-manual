---
owner: <security-program-manager-or-grc-role>
version: 1.0
review_date: <yyyy-mm-dd>
dashboard: <dashboard-name>
audience: <ops|leadership|board>
---

# KPI / KRI dashboard definition

Specification for a security metrics dashboard: each metric's formula, data source, owner, threshold, and the action a breach triggers.

Use when: building a new security dashboard, auditing an existing one, or when someone asks "where does this number come from?". Supports NIST SP 800-53 PM-6, CA-7; ISO/IEC 27001:2022 clause 9.1; NIST CSF 2.0 GV.OV.

> Definitions
> - **KPI** (key performance indicator): how well a security process runs. Owned by the team that runs it. Example: patch SLA compliance.
> - **KRI** (key risk indicator): how much exposure exists, set against risk appetite. Owned by the risk owner. Example: internet-facing hosts with known exploited vulns.
>
> Rules
> - Every metric has a formula a second person can reproduce from the source, and a query or export saved with the definition.
> - Each threshold maps to an action. A red metric with no action is decoration.
> - Thresholds: green = within target; amber = outside target but within appetite; red = outside risk appetite, escalate.
> - Leadership view: 8 to 12 metrics, one per question they actually ask. Ops view can be larger.
> - Show trend (last 6 periods), not only the current value. Show the denominator.
> - Measure coverage before effectiveness. A 100% patch rate on 60% of assets is a 60% answer.

## Metric definition table
| ID | Name | Type | Zone | Formula | Source / query | Owner role | Frequency | Green | Amber | Red | Action on red |
|---|---|---|---|---|---|---|---|---|---|---|---|

## Data quality
| Source | Freshness check | Completeness check | Known gaps |
|---|---|---|---|

## Change log
| Date | Change | Reason |
|---|---|---|

---

## Worked example: leadership security dashboard (monthly)

> Thresholds, SLA days and action deadlines below are suggested defaults, tune to your environment and your documented risk appetite.

| ID | Name | Type | Zone | Formula | Source | Owner | Freq | Green | Amber | Red | Action on red |
|---|---|---|---|---|---|---|---|---|---|---|---|
| M1 | Phishing-resistant MFA coverage | KPI | Identity | users with a phishing-resistant method registered and enforced / active workforce users | IdP auth methods report | iam-engineer | Monthly | ≥ 98% | 90-97.9% | < 90% | Named list of gaps to business unit heads; enforcement date set |
| M2 | Privileged accounts with standing access | KRI | Identity | privileged role assignments that are permanent (not JIT) / all privileged assignments | PIM / IAM export | iam-engineer | Monthly | ≤ 5% | 5.1-15% | > 15% | Convert to JIT within 30 days or exception |
| M3 | Asset coverage by EDR | KPI | Workload | assets with healthy EDR agent / assets in inventory (servers + endpoints) | EDR console + CMDB reconciliation | information-security-analyst | Weekly | ≥ 98% | 95-97.9% | < 95% | Unprotected asset list to owners; isolate unknown assets |
| M4 | Known exploited vulns past SLA, internet-facing | KRI | Workload | count of CISA KEV-listed findings on internet-facing assets open > 7 days | Vuln scanner filtered by KEV + exposure tag | vulnerability-management-engineer | Weekly | 0 | 1-3 | > 3 or any > 30 days | Emergency change; CISO notified |
| M5 | Critical/high vuln SLA compliance | KPI | Workload | findings closed within SLA (critical 15 d, high 30 d) / findings due in period | Vuln scanner | vulnerability-management-engineer | Monthly | ≥ 95% | 85-94.9% | < 85% | Owner review with engineering director |
| M6 | Mean time to contain (SEV1-2) | KPI | Detection & Response | sum(contained - detected) / count of SEV1-2 incidents in period | Incident tickets | incident-responder | Monthly (rolling 6 mo) | ≤ 4 h | 4-24 h | > 24 h | Postmortem review of slowest incident |
| M7 | Log source coverage | KPI | Detection & Response | critical log sources ingesting in last 24 h / critical log sources defined | SIEM health query | detection-engineer | Daily | 100% | 97-99.9% | < 97% | Page detection on-call |
| M8 | Sensitive data stores with public access | KRI | Data | count of data stores tagged confidential+ with public network access or public ACL | CSPM findings | cloud-security-engineer | Daily | 0 | n/a | ≥ 1 | Treat as SEV2 incident |
| M9 | Pipelines with long-lived cloud credentials | KRI | Delivery | pipelines using static cloud keys / all deploying pipelines | CI secret inventory scan | devops-engineer | Monthly | 0% | 1-5% | > 5% | Migration plan per team, 60 days |
| M10 | Overdue risk treatment actions | KRI | Governance | treatment actions past due / open treatment actions | Risk register | grc-analyst | Monthly | ≤ 10% | 10.1-25% | > 25% | Risk committee agenda item |
| M11 | Expired security exceptions | KRI | Governance | count of exceptions past expiry and not closed | Exception register | grc-analyst | Weekly | 0 | 1-2 | > 2 | Owner notified; asset owner's director escalated |
| M12 | AI apps in production with completed AI threat model | KPI | AI Systems | AI apps in prod with accepted threat model / AI apps in prod in inventory | AI inventory + threat model register | ai-security-engineer | Quarterly | 100% | 80-99% | < 80% | Launch gate enforcement review |

**Data quality**
| Source | Freshness | Completeness | Known gaps |
|---|---|---|---|
| CMDB | Synced daily; alert if > 48 h | Reconcile against cloud provider resource inventory monthly | Lab assets not in CMDB (R-055) |
| Vuln scanner | Scan age per asset < 7 days | Scanned assets / CMDB assets ≥ 95% | Containers only scanned at build |
| Incident tickets | Live | All SEV1-2 have detected and contained timestamps (validation rule) | Pre-2026 incidents lack contained time |

## Done when
- [ ] Each metric labeled KPI or KRI and tagged to one zone; every zone has at least one metric.
- [ ] Formula has an explicit numerator and denominator; a second person reproduced the value from the saved query.
- [ ] Red thresholds match the documented risk appetite.
- [ ] Every red has an action and an owner role.
- [ ] Data quality checks defined for each source; known gaps disclosed on the dashboard.
- [ ] Trend over at least 6 periods shown.
- [ ] Change log records any change to formula or threshold (no silent redefinitions).
