---
template: slo-sli-definition
owner: <service-owner-role> with <sre>
version: 1.0
review_date: <yyyy-mm-dd>
---

# SLO / SLI definition with error budget policy

Purpose: define what "reliable enough" means for one service, how it is measured, and what the team does when the budget runs out.

Use when: a service goes to production, a Tier changes, or the current SLO no longer matches user experience.

> Instructions: start from user journeys, not from metrics you happen to have. Pick 2 to 4 SLIs. Measure as close to the user as possible (load balancer or client, not the pod). Set the target from history plus user need, then sign the policy with product. An SLO that nobody will act on is decoration.

## 1. Service

| Field | Value |
|---|---|
| Service | |
| Tier | 1 / 2 / 3 |
| Owner team | |
| Product owner (role) | |
| Users | external / internal / machine |
| Critical user journeys | |
| Dependencies with their own SLOs | |

## 2. SLIs

> Format: SLI = good events / valid events. State what counts as valid (exclude health checks, bots you block, 4xx caused by the client).

| SLI | Type | Good event | Valid event | Measured at | Query |
|---|---|---|---|---|---|
| | availability | | | | |
| | latency | | | | |
| | freshness / correctness (data services) | | | | |

## 3. SLOs

| SLI | Target | Window | Budget (events or minutes) |
|---|---|---|---|
| | | 28 or 30 days rolling | |

## 4. Alerting

| Alert | Condition | Severity | Route |
|---|---|---|---|
| Fast burn | burn rate > 14.4 over 1h and 5m | page | on-call |
| Medium burn | burn rate > 6 over 6h and 30m | page | on-call |
| Slow burn | burn rate > 1 over 3d and 6h | ticket | team queue |

## 5. Error budget policy

> Agree these in advance so nobody negotiates during an incident.

*Numbers below are suggested defaults, tune to your environment.*

| Budget state | Consequence |
|---|---|
| > 50% remaining | Normal releases |
| 25 to 50% | Releases continue; reliability items prioritised in next sprint |
| < 25% | Only low-risk releases; extra review for risky changes |
| Exhausted | Release freeze except reliability and security fixes until budget recovers or 7 days pass with an approved recovery plan |
| Single incident spends > 20% of budget | Postmortem required with P1 action items |

Exceptions: security fixes always ship. Budget spent by a dependency outage is still counted but discussed with the dependency owner.

## 6. Security notes

- Abuse traffic (credential stuffing, scraping) that causes 5xx counts against the budget. Protecting the service is part of meeting the SLO.
- Requests blocked by WAF/rate limit are not valid events for the availability SLI; track block rate separately so you can spot a block rule hurting real users.
- Authentication errors (401/403) are excluded from availability, but a spike is a security signal: alert on it separately.

## 7. Sign-off

| Role | Agreed | Date |
|---|---|---|
| Product owner | | |
| Engineering lead | | |
| SRE | | |

---

## Worked example (fictional)

Service: `checkout-api`, Tier 1, external users via web and mobile. Journey: "pay for basket".

| SLI | Type | Good | Valid | Measured at |
|---|---|---|---|---|
| Checkout availability | availability | HTTP status < 500 | all `POST /v2/checkout` requests at the ALB, excluding WAF-blocked | ALB access logs → Prometheus via exporter |
| Checkout latency | latency | served in < 800 ms | same as above, status < 500 | ALB `target_processing_time` |

Queries:

```promql
sum(rate(alb_requests_total{route="/v2/checkout",code!~"5.."}[5m])) / sum(rate(alb_requests_total{route="/v2/checkout"}[5m]))
sum(rate(alb_request_duration_seconds_bucket{route="/v2/checkout",le="0.8"}[5m])) / sum(rate(alb_request_duration_seconds_count{route="/v2/checkout"}[5m]))
```

| SLI | Target | Window | Budget |
|---|---|---|---|
| Availability | 99.9% | 28 days | ~ 2,400 failed checkouts at 2.4M monthly requests (≈ 40 min full outage equivalent) |
| Latency | 99% < 800 ms | 28 days | 1% of requests may exceed 800 ms |

History check: last 90 days availability 99.94%, latency 99.3% under 800 ms, so targets are achievable with small margin.

Policy addition specific to this service: during the peak-sales freeze window, releases need SRE approval regardless of budget.

## Done when

- [ ] SLIs implemented as recording rules and visible on a dashboard
- [ ] Burn-rate alerts deployed, tested with `promtool test rules`, linked to runbooks
- [ ] Policy signed by product and engineering
- [ ] Review date set (quarterly)

Controls: NIST 800-53 CP-2 (contingency plan defines availability), SC-5, SI-4, SA-9 (external service SLAs). Google SRE Workbook "Implementing SLOs" and "Alerting on SLOs" chapters.
