---
template: production-readiness-review
owner: <sre>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Production readiness review (PRR)

Purpose: a go/no-go review before a new service (or major change) takes production traffic, covering reliability, operability and security together.

Use when: before first production launch, before moving a service up a Tier, or before SRE accepts on-call for it.

> Instructions: the service team fills the "Evidence" column with links, not prose. SRE marks each item pass / fail / n/a. Any fail in a "Blocker" row stops launch. Non-blocker fails become tickets with due dates. Review takes about an hour if the evidence is ready.

## 1. Service

| Field | Value |
|---|---|
| Service | |
| Tier requested | |
| Launch date | |
| Owner team | |
| Architecture diagram | link |
| Threat model | link |

## 2. Checklist

### Reliability

| # | Item | Blocker? | Evidence | Result |
|---|---|---|---|---|
| R1 | SLOs defined and signed (template `slo-sli-definition.md`) | yes | | |
| R2 | Burn-rate alerts deployed and linked to runbooks | yes | | |
| R3 | Runs in ≥ 2 zones; tolerates loss of one | yes (Tier 1) | | |
| R4 | Load tested to forecast peak × 1.5 | yes (Tier 1) | | |
| R5 | Timeouts, retries with backoff, circuit breakers on every dependency | no | | |
| R6 | Graceful shutdown and readiness probes | no | | |
| R7 | Capacity plan with limits and quotas | no | | |
| R8 | Backup and restore tested (stateful) | yes | | |
| R9 | DR plan matches Tier | yes (Tier 1) | | |

### Operability

| # | Item | Blocker? | Evidence | Result |
|---|---|---|---|---|
| O1 | Dashboards: golden signals per endpoint, dependency health | yes | | |
| O2 | Structured logs with request IDs; traces across services | no | | |
| O3 | Runbooks for every paging alert | yes | | |
| O4 | On-call rotation with ≥ 4 people trained | yes (Tier 1) | | |
| O5 | Deploy via pipeline with canary/staged rollout and tested rollback | yes | | |
| O6 | Feature flags for risky paths | no | | |

### Security

| # | Item | Blocker? | Evidence | Result |
|---|---|---|---|---|
| S1 | Threat model reviewed by AppSec; high risks mitigated | yes | | |
| S2 | AuthN/AuthZ on every endpoint; no unauthenticated admin routes | yes | | |
| S3 | Workload identity for cloud/service access; no static secrets in config | yes | | |
| S4 | Secrets in approved store with rotation | yes | | |
| S5 | Pipeline meets CI/CD security standard Level 1 (Level 2 for Tier 1) | yes | | |
| S6 | No Critical vulns with fix in image; image signed | yes | | |
| S7 | Internet exposure only via WAF/approved ingress; rate limits set | yes | | |
| S8 | Logs free of secrets/PII per policy; security logs shipped to SIEM | yes | | |
| S9 | Data classified; encryption at rest and in transit | yes | | |
| S10 | Abuse cases covered (enumeration, scraping, credential stuffing where relevant) | no | | |
| S11 | Incident contacts and SOC handoff documented | no | | |

### Governance

| # | Item | Blocker? | Evidence | Result |
|---|---|---|---|---|
| G1 | Owner, cost-centre, data-class tags | no | | |
| G2 | Third-party dependencies listed with SLAs | no | | |
| G3 | Privacy review done if personal data | yes (if applicable) | | |

## 3. Decision

| Decision | go / go with conditions / no-go |
|---|---|
| Conditions | |
| Reviewer roles | SRE, AppSec, service owner |
| Date | |

---

## Worked example (fictional)

Service: `loyalty-points-api`, requested Tier 2, launch in 3 weeks.

Results summary:

| # | Result | Note |
|---|---|---|
| R1 | pass | 99.5% availability, 99% < 500 ms, 28 days |
| R4 | n/a | Tier 2; load test done anyway at 2x forecast |
| R8 | fail (blocker) | PITR enabled on the database but restore never tested |
| O3 | fail (blocker) | 2 of 5 paging alerts have no runbook |
| S2 | pass | all routes behind API gateway JWT validation; `/admin/*` restricted to internal network and admin scope |
| S3 | pass | AKS workload identity to Cosmos DB, no keys |
| S7 | pass with note | rate limit 100 req/min per user token; per-IP limit missing on `/redeem` (S10 ticket) |
| S8 | fail (blocker) | request logging writes full JWT in `Authorization` header |
| S10 | fail (non-blocker) | points-redeem enumeration not rate-limited per IP; ticket due before launch +30d |

Decision: no-go. Re-review in 7 days. Re-review result: R8 restore test done (restored to a side account in 22 min), O3 runbooks added, S8 fixed by header redaction in the logging middleware and old logs purged. Decision: go with conditions (S10 by launch +30 days).

## Done when

- [ ] Every blocker passes
- [ ] Non-blocker fails have tickets with due dates
- [ ] Decision recorded with reviewer roles and date
- [ ] SRE on-call acceptance (if applicable) recorded

Controls: NIST 800-53 SA-11 (developer testing), CA-2, CM-4, CP-2, RA-3, SA-8.
