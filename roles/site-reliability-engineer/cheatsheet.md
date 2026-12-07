# Site Reliability Engineer: cheatsheet

Purpose: PromQL, kubectl, Linux, cloud and error budget arithmetic an SRE uses during incidents and SLO work.

Use when: on call, writing alerts, or doing the maths for an SLO. Metric names follow common exporters (Prometheus HTTP histograms, node_exporter, kube-state-metrics); adjust to yours.

---

## 1. Error budget maths

| SLO | Budget (fraction) | 30 days | 28 days | 7 days |
|---|---|---|---|---|
| 99% | 0.01 | 7h 12m | 6h 43m | 1h 41m |
| 99.5% | 0.005 | 3h 36m | 3h 22m | 50m 24s |
| 99.9% | 0.001 | 43m 12s | 40m 19s | 10m 5s |
| 99.95% | 0.0005 | 21m 36s | 20m 10s | 5m 2s |
| 99.99% | 0.0001 | 4m 19s | 4m 2s | 1m |

- Burn rate = observed error ratio / (1 − SLO). Burn rate 1 spends the budget exactly at window end.
- Time to exhaust = window / burn rate. At burn 14.4 a 30-day budget is gone in 50 hours; 2% of budget is spent per hour.
- Standard multi-window pairs (30-day SLO): page at 14.4 (1h long, 5m short) and 6 (6h long, 30m short); ticket at 1 (3d long, 6h short).

## 2. PromQL: SLIs

```promql
# Availability SLI: ratio of non-5xx requests (5m)
sum(rate(http_requests_total{job="<svc>",code!~"5.."}[5m]))
/
sum(rate(http_requests_total{job="<svc>"}[5m]))

# Error ratio (what burn-rate alerts use)
sum(rate(http_requests_total{job="<svc>",code=~"5.."}[1h]))
/
sum(rate(http_requests_total{job="<svc>"}[1h]))

# Latency SLI: share of requests faster than 300 ms (bucket le must exist)
sum(rate(http_request_duration_seconds_bucket{job="<svc>",le="0.3"}[5m]))
/
sum(rate(http_request_duration_seconds_count{job="<svc>"}[5m]))

# p95 / p99 latency by route
histogram_quantile(0.95, sum by (le, route) (rate(http_request_duration_seconds_bucket{job="<svc>"}[5m])))
histogram_quantile(0.99, sum by (le) (rate(http_request_duration_seconds_bucket{job="<svc>"}[5m])))

# Error budget remaining over 30d for a 99.9% SLO (1 = full, 0 = spent, <0 = overspent)
1 - (
  (sum(increase(http_requests_total{job="<svc>",code=~"5.."}[30d])) / sum(increase(http_requests_total{job="<svc>"}[30d])))
  / 0.001
)
```

## 3. PromQL: burn-rate alert (multi-window)

```yaml
groups:
- name: <svc>-slo
  rules:
  - record: svc:error_ratio:rate5m
    expr: sum(rate(http_requests_total{job="<svc>",code=~"5.."}[5m])) / sum(rate(http_requests_total{job="<svc>"}[5m]))
  - record: svc:error_ratio:rate1h
    expr: sum(rate(http_requests_total{job="<svc>",code=~"5.."}[1h])) / sum(rate(http_requests_total{job="<svc>"}[1h]))
  - alert: SLOFastBurn
    expr: svc:error_ratio:rate1h > (14.4 * 0.001) and svc:error_ratio:rate5m > (14.4 * 0.001)
    for: 2m
    labels: {severity: page}
    annotations:
      summary: "<svc> burning 30d error budget at >14.4x"
      runbook_url: "<link to runbooks/high-error-rate.md>"
```

```bash
promtool check rules slo-rules.yaml          # syntax check in CI
promtool test rules slo-rules.test.yaml      # unit-test alerts with synthetic series
```

## 4. PromQL: saturation and the "what changed" questions

```promql
# CPU throttling per container (high = limits too low)
sum by (namespace, pod) (rate(container_cpu_cfs_throttled_periods_total[5m])) / sum by (namespace, pod) (rate(container_cpu_cfs_periods_total[5m]))
# Memory working set vs limit
sum by (namespace, pod) (container_memory_working_set_bytes{container!=""}) / sum by (namespace, pod) (kube_pod_container_resource_limits{resource="memory"})
# Pod restarts in last 30m
increase(kube_pod_container_status_restarts_total[30m]) > 0
# Disk predicted full within 4h (node_exporter)
predict_linear(node_filesystem_avail_bytes{fstype!~"tmpfs|overlay"}[6h], 4*3600) < 0
# Filesystem used percent
1 - node_filesystem_avail_bytes{fstype!~"tmpfs|overlay"} / node_filesystem_size_bytes{fstype!~"tmpfs|overlay"}
# Request rate now vs same time last week (traffic anomaly; >2 worth a look, possible abuse)
sum(rate(http_requests_total{job="<svc>"}[5m])) / sum(rate(http_requests_total{job="<svc>"}[5m] offset 1w))
# Top client IPs / user agents if exported as labels (careful: high cardinality)
topk(10, sum by (client_ip) (rate(http_requests_total{job="<svc>"}[5m])))
# Is the target being scraped?
up{job="<svc>"} == 0
```

## 5. kubectl during incidents

```bash
kubectl get pods -n <ns> -o wide --sort-by=.status.startTime            # newest pods last: what just changed?
kubectl get events -n <ns> --sort-by=.lastTimestamp | tail -30
kubectl describe pod <pod> -n <ns> | sed -n '/State:/,/Events:/p'       # last state, exit codes, OOMKilled
kubectl logs <pod> -n <ns> --previous --tail=100                          # logs from the crashed container
kubectl logs -n <ns> -l app=<svc> --since=10m --max-log-requests=20 | grep -i error | sort | uniq -c | sort -rn | head
kubectl top pods -n <ns> --sort-by=memory
kubectl rollout history deployment/<svc> -n <ns>
kubectl get hpa -n <ns>                                                   # at max replicas?
```

## 6. Linux host triage

```bash
uptime; free -h; df -h; df -i                    # load, memory, disk, inodes
top -b -n1 | head -20
ss -s; ss -tanp state established | wc -l         # socket counts
ss -tan state time-wait | wc -l                   # many TIME_WAIT = connection churn
journalctl -p err --since "30 min ago" --no-pager | tail -50
dmesg -T | grep -iE 'oom|killed process|i/o error|nf_conntrack: table full'
sudo du -xh --max-depth=1 / 2>/dev/null | sort -rh | head -15
sudo lsof +L1 | head                               # deleted-but-open files holding disk space
curl -s -o /dev/null -w 'dns %{time_namelookup} connect %{time_connect} tls %{time_appconnect} ttfb %{time_starttransfer} total %{time_total}\n' https://<host>/health
```

## 7. Cloud-side signals

```bash
aws cloudwatch get-metric-statistics --namespace AWS/ApplicationELB --metric-name HTTPCode_Target_5XX_Count --dimensions Name=LoadBalancer,Value=<app/lb-name/id> --start-time <iso> --end-time <iso> --period 60 --statistics Sum
aws health describe-events --filter eventStatusCodes=open --region us-east-1   # AWS Health (API needs Business, Enterprise On-Ramp or Enterprise Support)
az monitor metrics list --resource <resource-id> --metric "Http5xx" --interval PT1M --aggregation Total -o table
gcloud monitoring dashboards list --format="table(displayName)"
```

Provider status pages: AWS Health Dashboard, Azure Service Health (`az rest` on resourceHealth or portal), Google Cloud Service Health.

## 8. Security triage questions (ask in every SEV)

| Question | Quick check |
|---|---|
| Is traffic from new sources? | top client IPs/ASNs at the WAF/LB vs last week |
| Are errors 401/403/429 rather than 5xx? | status code breakdown: credential stuffing or abuse looks like auth errors |
| Did a config/IAM/network change land outside the pipeline? | cloud audit log for the last 2h |
| Is a host doing something new? (outbound to odd IPs, new processes, CPU pegged with no traffic) | flow logs, EDR, `ss -tanp` |
| Would restarting destroy evidence? | if any of the above is yes, snapshot/preserve first and call SOC |

## 9. Decisions

| Situation | Do | Do not |
|---|---|---|
| Error spike right after a deploy | Roll back first, debug after | Debug in prod while users fail |
| Burn rate page but no user impact visible | Trust the SLI, check the SLI definition after | Silence the alert |
| Same alert fires and nobody acts | Delete or convert to ticket | Leave it "for visibility" |
| Suspected attack during outage | Restore with containment (WAF rule, rate limit), loop in SOC | Scale up blindly (cost, and it feeds the attacker) |
