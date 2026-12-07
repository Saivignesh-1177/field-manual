# Site Reliability Engineer: handbook

Purpose: what an SRE owns (reliability of production services, measured by SLOs), how the work is paced and measured, and where security is part of reliability rather than someone else's problem.

Use when: starting as an SRE, setting up an SRE function, or deciding who owns an SLO, a pager, a postmortem or a capacity plan.

---

## 1. What the role owns

The SRE owns the reliability contract between a service and its users: SLIs, SLOs, error budgets, alerting, on-call health, incident response process, postmortems, capacity and production readiness. SREs work with code, not just consoles: toil gets automated, fixes go through the delivery pipeline.

Security belongs here because an availability incident and a security incident often look the same at first (traffic spike = DDoS or launch; error spike = bad deploy or credential stuffing; disk full = log flood or exfil staging). The SRE is often first to see it and must know when to hand over to the SOC and how to preserve evidence while restoring service.

| Owns outright | Shares | Does not own (must not break) |
|---|---|---|
| SLO definitions and error budget policy (with product) | Incident command (with app teams, SOC for security incidents) | Feature roadmap |
| Alerting rules and paging policy | Capacity (with Cloud Eng, FinOps) | Cloud landing zone |
| On-call process, handoff, health metrics | Release safety (with DevOps) | Cluster platform internals (K8s platform) |
| Postmortem process and action tracking | Observability stack (with platform) | Detection content (SOC) |
| Production readiness reviews | DR tests (with Cloud Eng) | |
| Toil reduction and reliability automation | | |

---

## 2. Zone-by-zone responsibilities

### Identity

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| On-call production access | Just-in-time elevation for write access during incidents, logged | Break-glass path tested quarterly; read-only by default for all responders | AC-6, AC-2(2) |
| Service-to-service auth | Readiness review checks services use workload identity, not shared keys | mTLS or signed tokens between services, verified in PRR | IA-9, SC-8 |
| Tooling access (PagerDuty/Opsgenie, Grafana, status page) | SSO, MFA | SCIM provisioning, offboarding removes on-call schedule entries | AC-2 |

### Network

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Edge protection | Rate limits and WAF in front of public services | DDoS runbook with provider escalation path; per-client throttling | SC-5, SC-7 |
| Dependency timeouts | Every outbound call has a timeout and retry budget | Circuit breakers; retries with jitter, capped | SC-5, SI-17 (fail-safe) |
| Synthetic monitoring | External probes for each critical user journey | Probes from multiple regions, checked against TLS expiry | SI-4 |

### Data

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Telemetry hygiene | No secrets, tokens or full card numbers in logs/traces | Log scrubbing at the collector; PII fields classified | AU-3, SI-12, PT-2 |
| Backups for stateful services | Readiness review requires backup + restore test | Restore time is an SLO for data services | CP-9, CP-10 |
| Retention | Logs retained per policy | Hot/cold tiers, retention set by data class | AU-11 |

### Workload

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Resource limits | Requests/limits or instance sizing documented | Load-tested limits; autoscaling with max bounds (cost and abuse) | SC-5, CP-2(2) |
| Graceful degradation | Health checks distinguish liveness vs readiness | Load shedding and brownout modes tested | SC-5, SI-17 |
| Patching cadence | Base image age tracked | Rolling restarts proven safe so patching is boring | SI-2 |

### Detection & Response

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Alerting | Alerts on symptoms (SLO burn), not just causes | Multi-window, multi-burn-rate alerts; every page actionable | SI-4, IR-4 |
| Incident process | Severity levels, incident commander role, comms template | Security triage step in every SEV: "could this be malicious?" with SOC handoff | IR-4, IR-5, IR-6 |
| Evidence | Timeline kept during incidents | Snapshot/preserve before restart when compromise suspected | AU-9, IR-4 |
| Postmortems | Blameless postmortem for SEV1/2 within 5 business days | Action items tracked to closure; themes reviewed quarterly | IR-4 (lessons learned), IR-8 |

### Governance

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| SLO documents | Each Tier 1 service has an approved SLO | Error budget policy enforced (release freeze on exhaustion) | CP-2, SA-9 |
| Evidence for auditors | Incident log, postmortems, DR test results | Generated from tooling, not assembled by hand | CA-7, IR-5 |
| Third-party dependencies | SLA of critical vendors recorded | Dependency SLOs measured from your side | SA-9, SR-6 |

### Delivery

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Release safety | Canary or staged rollout for Tier 1 | Automated canary analysis gates rollout on SLIs | CM-3, CM-4 |
| Change correlation | Deploy markers on dashboards | Incident tooling auto-links recent changes | CM-3, AU-6 |
| Reliability code | Alert rules, dashboards, SLOs as code | Reviewed and tested in CI (promtool) | CM-2 |

### AI Systems

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| LLM-backed features | SLIs include provider error rate, latency, token quota usage | Fallback model/provider and degrade path; cost per request as an SLI | SC-5, SA-9 |
| AIOps / auto-remediation | Bots act only through approved runbooks with audit trail | Human approval for destructive actions; bot actions in postmortem timeline | AC-6, AU-12 |

---

## 3. Cadence calendar

| When | What | Output |
|---|---|---|
| Daily | On-call handoff; review overnight pages; check error budget burn for Tier 1 | Handoff note; tickets for noisy alerts |
| Weekly | Ops review: incidents, pages per shift, top noisy alerts, error budget status | Ops review notes, alert fixes |
| Weekly | Postmortem review meeting for last week's SEV1/2 | Approved postmortems, owners on actions |
| Monthly | SLO report per service; on-call health survey; toil estimate | SLO report, toil backlog |
| Monthly | Capacity check for Tier 1 (forecast vs limits, quotas) | Capacity notes |
| Quarterly | SLO review with product (still right targets?); capacity plan refresh; game day | Updated SLOs, capacity plan, game day report |
| Quarterly | Postmortem theme analysis | Top 3 systemic fixes |
| Semi-annual | DR test participation; on-call rotation redesign if needed | DR report |
| Annual | Production readiness re-review for Tier 1 services | PRR updates |

---

## 4. First 30 / 60 / 90 days

**Days 1 to 30**
- Shadow on-call for two rotations; read the last 10 postmortems.
- List Tier 1 services, their SLOs (if any), alert rules and owners.
- Measure: pages per shift, percent actionable, MTTA, MTTR for the last quarter.
- Find alerts that page on causes (CPU > 80%) rather than symptoms.

**Days 31 to 60**
- Write SLOs for the top 3 services using `templates/slo-sli-definition.md`; implement burn-rate alerts.
- Delete or downgrade the 10 noisiest non-actionable alerts (`runbooks/noisy-pager-cleanup.md`).
- Add a security triage question to the incident template and agree SOC handoff criteria.

**Days 61 to 90**
- Error budget policy signed by product and engineering leads.
- Run a game day on one Tier 1 dependency failure.
- Production readiness review process live for new services.
- First monthly SLO report.

---

## 5. How the role is measured

*Numbers below are suggested defaults, tune to your environment.*

| Metric | Formula | Target range | Notes |
|---|---|---|---|
| SLO attainment | good events / valid events over the SLO window (e.g. 28 days) | ≥ SLO target (e.g. 99.9%) | Per service, per SLI |
| Error budget remaining | 1 − (bad events / ((1 − SLO) × valid events)) | > 0 at window end; alert when burn rate is high | Budget, not uptime, drives decisions |
| Burn rate | observed error ratio / (1 − SLO) | Page at 14.4 over 1h (and 5m); ticket at 1 over 3d (example pair) | Multi-window reduces false pages |
| MTTA | mean(acknowledged_at − triggered_at) for pages | < 5 min | |
| MTTR (time to restore) | mean(resolved_at − started_at) for incidents | SEV1 < 1h, SEV2 < 4h | Report median and p90 too |
| Pages per on-call shift | pages / shifts | ≤ 2 per 12h shift | Google SRE book guidance range |
| Actionable page ratio | pages that required human action / pages | ≥ 80% | Rest are noise to fix |
| Postmortem action closure | actions closed by due date / actions due | ≥ 80% | Overdue P1 actions escalate |
| Toil percentage | hours on manual, repetitive, automatable work / total hours | ≤ 50% (aim lower) | Self-reported, monthly |
| Change-related incident ratio | incidents with a change as trigger / incidents | trending down | Links to DORA change failure rate |

---

## 6. RACI with neighbouring roles

| Activity | SRE | DevOps | Cloud Eng | K8s Platform | SOC / IR | App team | Product |
|---|---|---|---|---|---|---|---|
| SLO definition | R | I | I | C | I | R | A |
| Error budget policy enforcement | A/R | C | I | I | I | R | C |
| Alert rules for service SLOs | A/R | I | I | C | I | R | I |
| On-call rotation (service) | R | I | I | I | I | A/R | I |
| Incident command (availability) | A/R | C | C | C | C | R | I |
| Incident command (security) | R (support) | C | C | C | A/R | C | I |
| Postmortem | A/R | C | C | C | C | R | I |
| Capacity plan | A/R | I | R | R | I | C | C |
| Production readiness review | A/R | C | C | C | C | R | I |
| Release safety (canary analysis) | R | A/R | I | C | I | C | I |
| DR testing | R | I | A/R | R | I | R | I |

---

## 7. Failure modes

*Numbers below are suggested defaults, tune to your environment.*

| Failure mode | Early signal | Fix |
|---|---|---|
| SLOs nobody looks at | SLO dashboard views near zero; no budget decisions in 6 months | Tie release decisions to budget; monthly SLO report to leadership |
| 100% targets | SLO 100% or "five nines" without cost discussion | Set from user need and history; every 9 costs |
| Cause-based paging | Pages for CPU, memory, single pod restarts | Page on burn rate; causes go to dashboards/tickets |
| Hero culture | Same 2 people fix every incident | Runbooks, pairing on-call, rotation limits |
| Postmortems without follow-through | Same root cause in 3 postmortems | Action owners and due dates; theme review |
| Restart first, ask later | Compromised host restarted, evidence lost | Security triage question before destructive recovery |
| Observability blind spots | Incident found by customers | Synthetic checks per user journey; SLIs from the load balancer |
| Logging secrets | Tokens appear in log search | Scrub at the collector; scan logs for secret patterns |

---

## 8. What good looks like

| Level | Scope | Security signal | Ready for next level when |
|---|---|---|---|
| Junior | Takes on-call with backup, follows runbooks, writes clear timelines | Escalates odd patterns (unknown IPs, odd user agents) instead of ignoring them | Writes a runbook from an incident they handled |
| Mid | Owns SLOs and alerting for a service group; incident commander for SEV2 | Builds the "is this malicious?" step into incident flow; preserves evidence by default | Leads a SEV1 calmly and runs the postmortem |
| Senior | Sets reliability strategy, error budget policy, PRR standard across org | Designs abuse-resistant capacity (rate limits, autoscale caps); partners with SOC on joint playbooks | Reliability decisions are made with budget data across teams |

Interview signals:
- Can compute an error budget in minutes for a 99.9% / 30-day SLO (43.2 min) and explain burn rate.
- Knows why paging on CPU is usually wrong.
- Describes a blameless postmortem that still produced hard changes.
- Knows when a traffic spike is a security event and what they would preserve.

---

## 9. Files in this folder

- `cheatsheet.md`
- `templates/slo-sli-definition.md`
- `templates/incident-postmortem.md`
- `templates/on-call-handoff.md`
- `templates/capacity-plan.md`
- `templates/production-readiness-review.md`
- `runbooks/high-error-rate.md`
- `runbooks/latency-spike.md`
- `runbooks/disk-full.md`
- `runbooks/dependency-outage.md`
- `runbooks/noisy-pager-cleanup.md`

References: [Google SRE books](https://sre.google/books/) (SLO, alerting on SLOs chapters), [OpenSLO](https://openslo.com/), [NIST SP 800-61 Rev 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) (incident response), [DORA](https://dora.dev/), [Prometheus docs](https://prometheus.io/docs/).
