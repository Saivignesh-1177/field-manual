---
owner: Security leadership
version: 1.0
review_date: 2027-06-01
---

# Zone ownership map

One-page map of the 8 security zones and which role owns, contributes to, or is consulted on each.

Use when: deciding who owns a control, routing a finding, writing a RACI, or onboarding someone who asks "whose problem is this?".

> Role names match the folder slugs under `roles/`. If your org merges roles (common below ~200 staff), the merged person inherits every O of the roles they cover. If a zone has no O in your org, that is a finding: log it in the risk register.

## Legend
| Code | Meaning |
|---|---|
| **O** | Owns: accountable for the zone's controls, standards, and metrics. One O per zone per org. |
| **C** | Contributes: builds or runs controls in the zone day to day. |
| **I** | Informed or consulted: reviews designs, gives input before decisions, receives updates. |
| (blank) | No regular duty in the zone. |

The same O / C / I levels are used in every role handbook under `roles/`. RACI tables inside handbooks use the separate R / A / C / I scheme for individual activities.

## The zones
| Zone | Scope in one line |
|---|---|
| Identity | Workforce, customer, and machine identities; authN, authZ, privileged access, lifecycle. |
| Network | Segmentation, ingress/egress, DNS, private connectivity, WAF, DDoS. |
| Data | Classification, encryption, key management, DLP, backup, retention, privacy. |
| Workload | Compute, containers, serverless: hardening, patching, runtime protection. |
| Detection & Response | Logging, detections, triage, incident response, forensics. |
| Governance | Risk, policy, compliance, audits, evidence, third-party risk. |
| Delivery | CI/CD, IaC, source control, artifact signing, dependency and supply chain. |
| AI Systems | Models, prompts, agents, AI data pipelines, AI vendor use, AI-specific threats. |

## Ownership matrix
| Role (roles/ slug) | Identity | Network | Data | Workload | Detection & Response | Governance | Delivery | AI Systems |
|---|---|---|---|---|---|---|---|---|
| ai-security-engineer | C | | C | I | C | C | C | **O** |
| cloud-engineer | C | **O** | C | C | C | C | C | I |
| cloud-security-engineer | C | C | **O** | **O** | C | C | C | C |
| detection-engineer | I | I | I | I | **O** | C | I | C |
| devops-engineer | C | I | I | C | C | C | **O** | I |
| grc-analyst | C | | C | | I | **O** | I | C |
| iam-engineer | **O** | I | I | I | C | C | I | C |
| incident-responder | C | C | C | C | C | I | I | I |
| information-security-analyst | C | I | C | C | C | C | | I |
| kubernetes-platform-engineer | C | C | I | C | C | I | C | |
| security-engineer | I | I | C | C | I | I | C | C |
| site-reliability-engineer | I | C | C | C | C | I | C | |
| soc-analyst | I | I | I | I | C | | | I |
| vulnerability-management-engineer | I | C | I | C | C | C | C | I |

> Where duties from roles this manual does not have a folder for land:
> - Network security engineering (segmentation standards, WAF, DDoS, egress control): **cloud-engineer** owns the network build and design record; **cloud-security-engineer** sets the network guardrails and reviews designs.
> - Data security and security architecture (classification-driven encryption, key management, data perimeter, architecture review gate): **cloud-security-engineer**. Many orgs give Data to a data security or privacy engineer instead; if so, move the O and keep cloud-security-engineer as C.
> - Application security (secure design review, SAST/DAST, dependency CVEs, pentest scoping): **security-engineer**.
> - DevSecOps (pipeline security standard, OIDC federation for CI, signing, policy as code in pipelines): **devops-engineer** owns Delivery; **security-engineer** contributes the scanning gates.
>
> cloud-security-engineer holds two O cells (Data and Workload). In orgs large enough to split them, give Workload to the platform or workload security team and keep one O per zone.

## How to use the map
1. Finding arrives without an owner: find its zone, assign to the O role, cc C roles.
2. Design review: invite every I role (and the C roles that will build it) for the zones the design touches.
3. Metric reporting: the O role reports the zone's KPIs/KRIs (see [kpi-kri-dashboard.md](kpi-kri-dashboard.md)).
4. Org change: re-run this table, then update every RACI that cites a role that moved.

## Gaps to check at least yearly
- [ ] Exactly one O per zone, named team, named backup.
- [ ] AI Systems has an O even if the person also owns another zone.
- [ ] Every C role has the access it needs and no more (check with the IAM access review).
- [ ] Every zone has at least one metric on the dashboard.
