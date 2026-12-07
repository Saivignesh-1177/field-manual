---
owner: <security-partner-role>
version: 1.0
review_date: <yyyy-mm-dd>
project: <project-name>
gate: <design|pre-launch|post-launch>
decision: <approved|approved-with-conditions|not-approved>
---

# Project security review

Security assessment and sign-off for a project at the design or pre-launch gate, sized to the project's risk tier.

Use when: a new product, feature, integration, vendor, data flow, or AI capability reaches a design review or launch gate. Supports NIST SP 800-53 SA-8, SA-11, CA-2; ISO/IEC 27001:2022 Annex A 5.8, 8.25, 8.27; SOC 2 CC3.2, CC8.1.

> How to size it (the team fills section 1; security sets the tier). Tier criteria and SLA days are suggested defaults, tune to your environment.
> | Tier | Any of these | Review depth | SLA |
> |---|---|---|---|
> | 1 High | Internet-facing with regulated or customer data; new authN/authZ; payments; AI agent that takes actions; new third party with data access | Threat model + design review + pen test or focused test before launch | 15 business days |
> | 2 Medium | Internal app with confidential data; new cloud service type; new external API consumer | Questionnaire + design review + automated scans | 7 business days |
> | 3 Low | No new data class, no new exposure, follows a paved road pattern | Questionnaire + automated scans | 2 business days |
>
> The review blocks launch only on "must fix" items. Everything else becomes a tracked ticket. Unresolved must-fix needs a signed exception.

## 1. Intake (project team fills)
| Question | Answer |
|---|---|
| What it does, one paragraph | |
| Users (internal, customers, partners, public) | |
| Data classes stored, processed, sent | |
| Internet exposure (URLs, APIs) | |
| AuthN method and identity provider | |
| AuthZ model (roles, tenancy) | |
| Third parties and what data they get | |
| AI use (model, data sent, actions the AI can take) | |
| Infrastructure (cloud, account/subscription, runtime) | |
| Launch date | |
| Architecture diagram link | |

## 2. Review checklist by zone
| Zone | Check | Result (pass / fail / N/A) | Evidence |
|---|---|---|---|
| Identity | SSO via corporate IdP; MFA; no shared accounts; service identities use federation or managed identity | | |
| Identity | AuthZ enforced server side; tenant isolation tested | | |
| Network | Only required ports exposed; WAF on internet endpoints; private endpoints for data stores | | |
| Data | Data classified; encryption at rest (managed or customer keys per policy); TLS 1.2+; retention defined | | |
| Data | Personal data: privacy review done, data minimized | | |
| Workload | Hardened base image; no critical/high vulns older than SLA; runtime runs as non-root | | |
| Detection & Response | Auth, admin, and data access events logged to SIEM; alert owners named; runbook exists | | |
| Governance | Asset registered; owner named; vendor review done for each third party | | |
| Delivery | Code in managed repo with branch protection; SAST, SCA, secret scan, IaC scan in pipeline; signed artifacts | | |
| AI Systems | Prompt injection tested; tool permissions least-privilege; human approval for high-impact actions; model provider data terms reviewed | | |

## 3. Findings
| ID | Finding | Severity | Must fix before launch? | Owner role | Ticket | Status |
|---|---|---|---|---|---|---|

## 4. Decision
| Item | Value |
|---|---|
| Decision | |
| Conditions | |
| Residual risks accepted (link to exception / risk register) | |
| Post-launch check date | |
| Reviewer role / date | |
| Project owner acknowledgement / date | |

---

## Worked example

```
project: Partner Reporting API   gate: pre-launch   decision: approved-with-conditions
```

**Intake (summary).** REST API letting 12 partners pull daily aggregated sales reports. Data: partner commercial data (confidential), no personal data. Internet-facing at `api.<example-domain>/partner/v1`. AuthN: OAuth 2.0 client credentials via API gateway; partners get one client per environment. AuthZ: partner ID claim maps to row-level filter. Runs on managed containers in `<subscription-id>`. No AI. Launch 2026-10-20. Tier 1 (internet-facing, new external consumers).

**Checklist results (excerpt)**
| Zone | Check | Result | Evidence |
|---|---|---|---|
| Identity | Tenant isolation | Fail | Test with partner A token requesting `?partner_id=B` returned B's data on the `/export` endpoint (filter applied on `/reports` only) |
| Identity | Client secrets | Pass with note | Secrets 180-day expiry; recommend private key JWT for partners that support it |
| Network | WAF + rate limits | Pass | Gateway policy: 100 req/min per client |
| Data | Encryption | Pass | Platform-managed keys, TLS 1.2+ enforced at gateway |
| Detection & Response | Logging | Fail | Gateway logs not forwarded to SIEM |
| Delivery | Pipeline scans | Pass | SAST, SCA, secret scan, image scan green; image signed |

**Findings**
| ID | Finding | Sev | Must fix? | Owner | Ticket | Status |
|---|---|---|---|---|---|---|
| F1 | Broken object level authorization on `/export` | Critical | Yes | security-engineer + API team | API-77 | Fixed, retested 2026-10-14 |
| F2 | Gateway logs not in SIEM; no alert on auth failures per client | High | Yes | detection-engineer | DET-390 | Fixed 2026-10-16 |
| F3 | Client secret auth instead of key-based | Medium | No | iam-engineer | IAM-221 | Open, due 2027-01-31 |
| F4 | No partner offboarding step to revoke client | Medium | No | Partner ops | OPS-58 | Open, due 2026-11-15 |

**Decision:** approved with conditions. F3 and F4 tracked; risk R-072 (score 6). Post-launch check 2026-11-20: confirm alerts firing and partner client inventory matches contract list.

## Done when
- [ ] Tier set by security using the table, with the reason.
- [ ] Every zone row has a result and evidence; N/A explained.
- [ ] Tier 1: threat model attached and focused test done.
- [ ] Every finding has severity, owner, ticket; must-fix items retested.
- [ ] Unfixed must-fix items have a signed exception or launch is blocked.
- [ ] Residual risks in the risk register.
- [ ] Post-launch check scheduled.
- [ ] Project owner acknowledged conditions in writing.
