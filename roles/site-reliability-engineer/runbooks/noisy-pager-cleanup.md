# Runbook: noisy pager cleanup

Purpose: cut pages to the ones that need a human now, without losing coverage of real failures or security signals.

Use when: pages per shift > 2, actionable ratio < 80%, on-call survey complains about noise, or as a monthly hygiene task.

## Trigger

Weekly ops review shows noise targets missed, or an on-call engineer flags alert fatigue.

## Preconditions

- Export of pages for the last 30 days from the paging tool (alert name, service, time, ack time, resolve time, notes).
- Access to alert rule repo (Prometheus rules, cloud alert rules as code).

## Steps

### 1. Pull the data

```promql
# Evaluation samples spent firing per paging alert over 7 days (proxy for how long each fired)
sort_desc(sum by (alertname) (count_over_time(ALERTS{alertstate="firing",severity="page"}[7d])))
```

```bash
amtool alert query --alertmanager.url=<alertmanager-url>                         # currently firing
amtool silence query --alertmanager.url=<alertmanager-url>                       # active silences (old ones hide problems)
```

Build a table from the paging tool export:

| Alert | Pages (30d) | % acked < 5 min | % with action taken | Median time to auto-resolve | Owner |
|---|---|---|---|---|---|

### 2. Classify each alert

| Class | Test | Action |
|---|---|---|
| Actionable, urgent | human must act within minutes to protect users | keep as page; check runbook exists |
| Actionable, not urgent | needs action within a day | move to ticket route |
| Auto-resolves | resolves in < 10 min without action, > 50% of time | raise `for:` duration, or delete |
| Cause, not symptom | CPU, memory, single pod restart, queue depth with no user impact | replace with SLO burn alert; keep cause on dashboard |
| Duplicate | fires with another alert for the same incident | inhibit (Alertmanager `inhibit_rules`) or group |
| Nobody knows | no owner, no runbook | find owner within 1 week or delete |
| Security signal | auth failure spikes, WAF block surge, new admin, audit log stopped | do not delete; route to SOC queue if SRE cannot act |

### 3. Change rules as code

Examples of the common fixes:

```yaml
# Raise the for: duration so blips do not page
- alert: PodCrashLooping
  expr: increase(kube_pod_container_status_restarts_total[15m]) > 3
  for: 15m
  labels: {severity: ticket}       # was page
```

```yaml
# Alertmanager: suppress per-pod alerts while the service-level alert is firing
inhibit_rules:
- source_matchers: [alertname="SLOFastBurn"]
  target_matchers: [severity="ticket"]
  equal: [service]
```

```bash
promtool check rules rules/*.yaml
promtool test rules tests/*.yaml
amtool check-config alertmanager.yml
```

### 4. Clean silences

Expire silences older than 7 days or without a ticket in the comment:

```bash
amtool silence query --alertmanager.url=<alertmanager-url> -o extended
amtool silence expire --alertmanager.url=<alertmanager-url> <silence-id>         # ⚠️ alert may start firing again
```

Silencing is a temporary tool with an owner and an end time, never a fix.

### 5. Check coverage did not drop

For every deleted or downgraded page, answer: "If the thing it watched breaks, what pages now?" Usually the SLO burn alert. If nothing does, keep it or write the burn alert first.

### 6. Report

Post before/after in the weekly ops review: pages per shift, actionable ratio, alerts removed/downgraded/fixed.

## Verification

- [ ] Pages per shift ≤ 2 over the next 2 weeks
- [ ] Actionable ratio ≥ 80%
- [ ] No incident missed because of a removed page (check next postmortems)
- [ ] Every remaining paging alert has a `runbook_url` annotation

## Rollback

Revert the rule PR. Rules are in git; downgrades are one-line changes.

## Evidence to keep

- Classification table with decision per alert
- PR links
- Before/after metrics

Controls: NIST 800-53 SI-4 (system monitoring, alert tuning), IR-4, AU-6 (review and analysis). Security signals keep their routing even when SRE pages are trimmed.
