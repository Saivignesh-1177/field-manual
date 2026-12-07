# Runbook: high error rate

Purpose: bring a service's error rate back under its SLO threshold, quickly separating bad change, dependency failure, capacity, and attack.

Use when: `SLOFastBurn` / `SLOMediumBurn` pages, 5xx rate alert fires, or synthetic checks fail.

## Trigger

Burn-rate alert on the availability SLI, or 5xx ratio above threshold at the load balancer.

## Preconditions

- Access to dashboards, logs, deploy history, and read access to the cluster/cloud account.
- Incident channel opened for SEV1/SEV2; IC assigned.

## Steps

### 1. Confirm and size (2 min)

```promql
sum(rate(http_requests_total{job="<svc>",code=~"5.."}[5m])) / sum(rate(http_requests_total{job="<svc>"}[5m]))
sum by (code) (rate(http_requests_total{job="<svc>"}[5m]))
sum by (route) (rate(http_requests_total{job="<svc>",code=~"5.."}[5m]))
```

Which status codes? Which routes? All pods or some? All zones or one?

| Pattern | Likely cause | Go to |
|---|---|---|
| Started within 30 min of a deploy/config change | change | Step 2 |
| 502/503/504 at LB, pods healthy | LB/ingress, timeouts, or upstream not ready | Step 4 |
| One route, one dependency in the stack trace | dependency | `dependency-outage.md` |
| All routes, CPU/memory saturated | capacity | Step 4 |
| One zone / one node | infra | Step 4 |
| 401/403/429 spike rather than 5xx, or new client IPs | abuse | Step 3 |

### 2. Recent change? Roll back first

```bash
kubectl rollout history deployment/<svc> -n <ns>
gh run list --workflow deploy.yml --limit 5
```

If a change landed in the window: roll back through the pipeline (`../../devops-engineer/runbooks/rollback-bad-release.md`). Debug after.

### 3. Security triage (always ask, 3 min)

- Client mix: top IPs/ASNs/user agents at WAF or LB vs last week.
- Status mix: auth failures spiking = credential stuffing; 5xx on one expensive route with new clients = application DoS.
- Audit log: any IAM, network or secret change outside the pipeline in the last 2 hours.

```bash
aws wafv2 get-sampled-requests --web-acl-arn <acl-arn> --rule-metric-name <rule-metric> --scope REGIONAL --time-window StartTime=<iso>,EndTime=<iso> --max-items 100
```

If malicious: page SOC, apply containment (WAF rate/geo/bot rule, block route), preserve logs. Do not restart or delete pods that may hold evidence without SOC agreement.

### 4. Capacity or infrastructure

```bash
kubectl get pods -n <ns> -l app=<svc> -o wide
kubectl top pods -n <ns> -l app=<svc>
kubectl get hpa -n <ns>
kubectl get events -n <ns> --sort-by=.lastTimestamp | tail -30
kubectl logs -n <ns> -l app=<svc> --since=10m --max-log-requests=20 | grep -iE 'error|exception' | sort | uniq -c | sort -rn | head -20
```

| Finding | Mitigation |
|---|---|
| HPA at max, CPU high | raise max replicas within capacity plan; check cost cap |
| OOMKilled / restarts | raise memory limit temporarily, look for leak |
| Pods failing readiness on one node/zone | cordon node: `kubectl cordon <node>`; shift traffic from zone |
| Connection pool exhausted (DB, HTTP client) | reduce concurrency, scale DB proxy, see postmortem patterns |

### 5. Communicate

Post every 15 min in the incident channel: impact, current hypothesis, next action, ETA for next update. Update status page for SEV1/SEV2 user-facing impact.

## Verification

- [ ] Error ratio below SLO threshold for 15 minutes
- [ ] Burn-rate alert resolved
- [ ] Synthetic checks green

## Rollback

Undo any temporary mitigations once the fix is in: replica max, memory limits, WAF emergency rules (keep if they block real abuse, but convert to code), cordoned nodes (`kubectl uncordon`).

## Evidence to keep

- Graphs (error rate, by code, by route) for the incident window
- Deploy/change list for the window
- Security triage outcome and SOC ticket if raised
- Timeline for the postmortem

Controls: NIST 800-53 IR-4, SI-4, SC-5, CM-3.
