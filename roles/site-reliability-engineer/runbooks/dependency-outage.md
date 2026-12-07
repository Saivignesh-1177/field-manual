# Runbook: dependency outage

Purpose: keep your service as healthy as possible while something it depends on (internal service, database, cloud service, SaaS API, identity provider) is failing, and recover cleanly when it returns.

Use when: errors or latency trace back to one dependency, a provider posts an incident, or a circuit breaker opens.

## Trigger

- Error/latency runbook points to a dependency, or
- Provider status page / AWS Health / Azure Service Health / Google Cloud Service Health shows an incident in a region you use.

## Preconditions

- Dependency map for the service (PRR / architecture diagram), with which calls are critical vs optional.
- Contact path for internal dependency owners and vendor support (contract tier, case portal).

## Steps

### 1. Confirm it is the dependency (5 min)

```promql
sum by (target, code) (rate(http_client_requests_total{job="<svc>"}[5m]))
histogram_quantile(0.99, sum by (le, target) (rate(http_client_request_duration_seconds_bucket{job="<svc>"}[5m])))
```

```bash
curl -sS -m 5 -o /dev/null -w '%{http_code} %{time_total}\n' https://<dependency-host>/health
dig +short <dependency-host>                                        # DNS still resolving? to expected addresses?
aws health describe-events --filter eventStatusCodes=open,services=<SERVICE> --region us-east-1
```

Check whether other consumers of the dependency also see it (shared channel, dependency's dashboard). If only you: suspect your side (credentials expired, network rule, quota, client bug).

### 2. Security angle

| Symptom | Consider |
|---|---|
| Auth failures from a dependency right after a secret rotation | wrong/old secret, not an outage |
| Dependency DNS now resolves to unexpected IPs | DNS hijack or misconfiguration: stop sending data, page SOC |
| TLS errors (certificate mismatch / unknown CA) from a dependency | expired cert or interception; do not disable verification |
| Identity provider outage | do not create local bypass accounts; use documented break-glass only |

Never "fix" by turning off TLS verification, widening firewall rules to any, or hard-coding a fallback credential.

### 3. Protect your service

| Lever | Action |
|---|---|
| Timeouts | lower client timeout to fail fast (threads/connections are not held) |
| Retries | ensure capped retries with backoff and jitter; disable retries if the dependency is hard down (avoid retry storm) |
| Circuit breaker | open it so calls fail fast; check it half-opens later |
| Degrade | serve cached/stale data, hide the feature, queue writes for later |
| Feature flag | turn off the feature that needs the dependency |
| Failover | switch to secondary region/provider if the DR plan allows |

### 4. Communicate

- Incident channel: "Dependency <X> degraded since <time>. Our impact: <...>. Mitigation: <...>."
- Raise vendor case at the right severity; record case number.
- Status page: describe your users' impact, not the vendor's internals.

### 5. Recovery

- When the dependency recovers, watch for thundering herd: queued work and retries arriving at once. Drain queues at a controlled rate.
- Close circuit breakers, restore timeouts, flip flags back in steps.
- Reconcile data written in degraded mode (queued writes, stale reads that triggered decisions).

## Verification

- [ ] Dependency healthy from your side for 30 min
- [ ] Your SLIs at baseline
- [ ] Temporary mitigations reverted or codified
- [ ] Backlog drained, reconciliation done

## Rollback

Every mitigation above is reversible; list each with time applied and time reverted in the incident timeline.

## Evidence to keep

- Dependency error/latency graphs
- Provider incident ID / vendor case number
- Budget impact (counts against your SLO; note for SLA claim if applicable)

## After

- Was the dependency marked critical when it could have been optional? Make it optional.
- Does the dependency's SLO support yours? A 99.9% service cannot sit on two serial 99.9% dependencies without margin (0.999 × 0.999 ≈ 99.8%).

Controls: NIST 800-53 SA-9 (external system services), CP-2, CP-8, SC-5, SI-17, IR-4.
