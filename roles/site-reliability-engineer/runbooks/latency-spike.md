# Runbook: latency spike

Purpose: find where time is being spent when a service slows down, and restore latency SLO without making things worse.

Use when: latency SLO burn alert fires, p95/p99 jumps, or users report slowness.

## Trigger

Latency SLI burn alert or p99 above threshold for 5+ minutes.

## Preconditions

Dashboards with latency by route and by dependency; tracing if available.

## Steps

### 1. Shape of the spike (3 min)

```promql
histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket{job="<svc>"}[5m])))
histogram_quantile(0.99, sum by (le, route) (rate(http_request_duration_seconds_bucket{job="<svc>"}[5m])))
sum(rate(http_requests_total{job="<svc>"}[5m]))                                      # did traffic change?
sum(rate(http_requests_total{job="<svc>"}[5m])) / sum(rate(http_requests_total{job="<svc>"}[5m] offset 1w))
```

| Pattern | Likely cause |
|---|---|
| All routes, traffic up | saturation |
| All routes, traffic flat | change, noisy neighbour, dependency, GC |
| One route | that route's dependency or query |
| p99 only, p50 flat | tail: retries, lock contention, GC pauses, one slow pod/zone |
| Starts at a fixed time daily | batch job, backup, cron |

### 2. Where is the time?

With tracing: open slowest traces for the route; find the longest span.

Without tracing, check dependencies directly:

```bash
curl -s -o /dev/null -w 'dns %{time_namelookup} connect %{time_connect} tls %{time_appconnect} ttfb %{time_starttransfer} total %{time_total}\n' https://<dependency-host>/health
```

```promql
# Outbound client latency if instrumented
histogram_quantile(0.99, sum by (le, target) (rate(http_client_request_duration_seconds_bucket{job="<svc>"}[5m])))
# CPU throttling (limits too tight look like latency)
sum by (pod) (rate(container_cpu_cfs_throttled_periods_total{namespace="<ns>"}[5m])) / sum by (pod) (rate(container_cpu_cfs_periods_total{namespace="<ns>"}[5m]))
```

Database: check active sessions, lock waits, slow query log, replica lag. One new missing index after a migration is a common cause.

### 3. Security check

- Traffic up with a new client mix on an expensive route (search, export, report) = possible scraping or application DoS.
- Slow TLS handshakes plus high connection counts from few IPs = connection exhaustion attack.
- A host with high CPU and low request count may be running something it should not (cryptominer). Check processes before restart; call SOC if unexplained.

### 4. Mitigate

| Cause | Mitigation |
|---|---|
| Recent change | roll back |
| Saturation | scale out (within cap), shed load on non-critical routes |
| CPU throttling | raise CPU limit or remove CPU limit per platform policy |
| Slow dependency | lower timeout, enable fallback/cache, circuit-break (see `dependency-outage.md`) |
| Slow query | kill runaway query (with DB owner), add index via change process |
| Abuse | WAF rate rule on the route, require auth, page SOC |
| One bad pod/node | ⚠️ delete pod (`kubectl delete pod <pod> -n <ns>`) or cordon node, after evidence check |

## Verification

- [ ] p99 back under SLO threshold for 15 min
- [ ] Burn alert resolved
- [ ] Traffic and error rate normal (mitigation did not trade latency for errors)

## Rollback

Revert temporary scale-ups, limit changes, WAF rules after the root fix (or codify them).

## Evidence to keep

- Latency graphs by route, slow trace IDs
- Dependency latency results
- Mitigations applied with timestamps

Controls: NIST 800-53 SC-5, SI-4, IR-4.
