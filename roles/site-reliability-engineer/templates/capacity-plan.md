---
template: capacity-plan
owner: <sre> with <service-owner-role>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Capacity plan

Purpose: show that a service has enough headroom for forecast demand plus failure and abuse scenarios, and name the first thing that will run out.

Use when: quarterly for Tier 1 services, before a known peak (launch, sale, season), after a load test, or when a quota/limit incident happened.

> Instructions: plan for N+1 (lose one zone or one node pool and still meet SLO). Every resource with a hard limit (quota, DB connections, IP addresses, licence) gets a row. Include abuse: what happens at 3x traffic from bots, and where is the cap. Scaling without a cap is a cost and denial-of-wallet risk.

## 1. Scope

| Field | Value |
|---|---|
| Service | |
| Planning horizon | next 2 quarters |
| Demand driver | requests/s, active users, jobs/day, GB stored |
| Known peaks | |
| SLO that capacity must protect | |

## 2. Demand forecast

| Period | Driver value (p50) | Driver value (peak) | Basis |
|---|---|---|---|
| Current | | | measured |
| +3 months | | | growth trend / product forecast |
| +6 months | | | |

## 3. Unit capacity

> From a load test, not a guess. "One pod handles X rps at p99 < SLO latency with CPU < 70%."

| Unit | Throughput at SLO | Bottleneck at saturation | Test date |
|---|---|---|---|

## 4. Resource table

| Resource | Current use | Limit (hard) | Needed at +6m peak with N+1 | Headroom | Runs out when | Action |
|---|---|---|---|---|---|---|
| Compute (pods/instances) | | | | | | |
| vCPU quota (region) | | | | | | |
| DB connections | | | | | | |
| DB storage / IOPS | | | | | | |
| Subnet IPs (pods/nodes) | | | | | | |
| Third-party API rate limits | | | | | | |
| Message queue throughput | | | | | | |

## 5. Failure and abuse scenarios

| Scenario | Expected load | Can we meet SLO? | Control |
|---|---|---|---|
| Lose one AZ/zone | | | |
| 3x bot traffic on login/search | | | WAF rate rule, per-client limits, autoscale max |
| Retry storm after dependency outage | | | retry budget, circuit breaker |
| Batch job overlaps peak | | | scheduling, priority |

## 6. Autoscaling settings

| Component | Min | Max | Metric | Scale-up time | Max cost/hour at max |
|---|---|---|---|---|---|

## 7. Decisions and asks

| Ask | Owner | Due | Cost impact |
|---|---|---|---|

---

## Worked example (fictional)

Service: `search-api`, Tier 1. Horizon: Q1 to Q2. Driver: requests/s. Peak: seasonal sale week in Q2.

| Period | p50 rps | Peak rps | Basis |
|---|---|---|---|
| Current | 1,800 | 4,200 | 30-day metrics |
| +3m | 2,100 | 4,900 | 5% monthly growth |
| +6m (sale) | 2,400 | 9,500 | last sale peak × 1.15 |

Unit: one pod (2 vCPU) serves 220 rps at p99 < 250 ms (load test 2026-11-18); bottleneck is CPU in query parsing.

| Resource | Now | Limit | Needed at sale with N+1 | Headroom | Runs out | Action |
|---|---|---|---|---|---|---|
| Pods | 20 | HPA max 40 | 9,500 / 220 = 44, ×1.5 for zone loss across 3 zones = 66 | short by 26 | sale week | raise HPA max to 70 |
| Node pool vCPU | 96 | cluster autoscaler max 160 | 66 × 2 = 132 + system 16 = 148 | 12 | sale week | raise max to 200 |
| Regional vCPU quota | 240 used | 320 | 240 − 96 + 200 = 344 | negative | at new max | request quota 480 (ticket raised) |
| Pod subnet IPs | 1,100 used | /20 = 4,091 usable | +50 pods | fine | n/a | none |
| Search cluster (managed) | 6 data nodes | n/a | load test says 9 at 9,500 rps | 3 nodes | sale week | scale to 9 two weeks before |

Abuse: scraping bots reached 2,000 rps last sale. WAF rate rule: 600 requests / 5 min per IP on `/search`, bot-control managed rules on. HPA max is a deliberate cap: at 70 pods the max cost is ~ 14 USD/hour for search pods; above that we shed load (HTTP 429) rather than scale.

## Done when

- [ ] Unit capacity from a load test in the last 6 months
- [ ] Every hard limit listed with headroom
- [ ] N+1 and abuse scenarios answered
- [ ] Quota/limit requests raised with ticket IDs
- [ ] Review date before the next known peak

Controls: NIST 800-53 CP-2(2) (capacity planning), SC-5 (denial-of-service protection), SC-6 (resource availability), SA-9.
