---
template: incident-postmortem
owner: <incident-commander-role>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Incident postmortem (blameless)

Purpose: record what happened, why the system allowed it, and what will change, without blaming people.

Use when: every SEV1 and SEV2, any incident that spent > 20% of an error budget, any security incident, and any near miss someone wants to learn from.

> Instructions: draft within 2 business days, review within 5. Write about systems and decisions, not people's failings. Use roles, not names. "Why did it make sense at the time?" is the key question. Each action item must have an owner role, due date and ticket. If this was a security incident, coordinate with the SOC/IR lead on what can be shared widely; keep indicators and sensitive details in the restricted IR record and link it.

## 1. Summary

| Field | Value |
|---|---|
| Incident ID | |
| Severity | SEV1 / SEV2 / SEV3 |
| Status | draft / in review / final |
| Start (UTC) | |
| Detected (UTC) | |
| Mitigated (UTC) | |
| Resolved (UTC) | |
| Duration of user impact | |
| Services affected | |
| Error budget consumed | % of 28/30-day budget |
| Security incident? | no / yes (IR record: <link>) |
| Incident commander (role) | |

One-paragraph summary a non-engineer can read:

## 2. Impact

| Who | What they experienced | How many | For how long |
|---|---|---|---|

Data impact: none / delayed / lost / exposed (if exposed, IR and privacy notified at <time>).

## 3. Timeline (UTC)

| Time | Event | Source |
|---|---|---|

> Include: trigger, first signal, detection, page, ack, key decisions (and options considered), mitigation, resolution. Mark the gap between first signal and detection.

## 4. Detection

- How was it detected? (alert / customer / employee / third party)
- Time to detect = detected − start:
- Would an existing alert have caught it sooner? Why did it not?

## 5. Contributing factors

> There is rarely one root cause. List the conditions that together allowed the incident. Cover: technical trigger, latent conditions, process, tooling, and why safeguards did not stop it.

| Factor | Type (trigger / latent / process / tooling) | Evidence |
|---|---|---|

Security questions (answer every time):
- Could this have been caused or worsened by an attacker? What rules that out?
- Did recovery actions destroy any evidence?
- Were any credentials, tokens or data exposed in logs, tickets or chat during response?

## 6. What went well

## 7. What was hard / where we got lucky

## 8. Action items

| # | Action | Type (prevent / detect / mitigate / process) | Priority | Owner (role) | Due | Ticket |
|---|---|---|---|---|---|---|

> P1 = prevents recurrence of a SEV1/2, due ≤ 30 days. P2 ≤ 90 days. Avoid "be more careful" actions; change the system.

## 9. Review

| Reviewer role | Date | Comments addressed |
|---|---|---|

---

## Worked example (fictional)

| Field | Value |
|---|---|
| Incident | INC-2026-1142 |
| Severity | SEV2 |
| Start / detected / mitigated / resolved | 13:02 / 13:09 / 13:31 / 14:10 UTC |
| Impact | 23 minutes of elevated checkout failures (peak 18% of requests) |
| Budget consumed | 61% of 28-day availability budget |
| Security incident | no (ruled out, see below) |

Summary: a configuration change raised the database connection pool size on `checkout-api` from 20 to 80 per pod. During normal afternoon autoscaling to 30 pods, total connections exceeded the database `max_connections` (2,000). New connections were refused and checkout requests failed until the change was rolled back.

Timeline:

| Time | Event |
|---|---|
| 12:41 | Config PR merged and deployed (pool 20 → 80), reviewed and approved; tests passed in staging (3 pods) |
| 13:02 | HPA scales from 22 to 26 pods; DB connections reach 2,000 |
| 13:03 | First `too many connections` errors in app logs (no alert on this) |
| 13:09 | SLOFastBurn page fires |
| 13:12 | On-call acks; sees error spike started after deploy |
| 13:19 | Security triage: errors are 5xx from DB refusal, no change in client mix, no IAM/network changes in audit log in prior 2h. Not malicious. |
| 13:24 | Rollback started via pipeline |
| 13:31 | Error rate back to baseline |
| 14:10 | Resolved after 30 min of stable metrics |

Contributing factors:

| Factor | Type |
|---|---|
| Pool size × max pods (80 × 40 = 3,200) exceeded DB limit; nobody computed the product | latent |
| Staging runs 3 pods so the limit is never reached there | tooling |
| No alert on DB connection saturation | detection |
| Config changes deploy without canary | process |

Action items:

| # | Action | Type | Pri | Owner | Due |
|---|---|---|---|---|---|
| 1 | CI check: fail if pool_size × HPA maxReplicas > 80% of DB max_connections | prevent | P1 | checkout team | +14d |
| 2 | Alert: DB connections > 85% of max for 5 min (ticket), > 95% (page) | detect | P1 | SRE | +7d |
| 3 | Route config changes through the same canary as code | process | P2 | DevOps | +60d |
| 4 | Evaluate RDS Proxy / PgBouncer to decouple pod count from DB connections | mitigate | P2 | checkout team | +90d |

## Done when

- [ ] Reviewed by IC, service owner, SRE (and SOC if security-relevant)
- [ ] Every action has owner role, due date, ticket
- [ ] Error budget impact recorded on the SLO report
- [ ] Shared at the weekly postmortem review
- [ ] Final status set; sensitive details kept in restricted IR record only

Controls: NIST 800-53 IR-4 (incident handling, lessons learned), IR-5, IR-6, IR-8. NIST SP 800-61 Rev 3 (post-incident activity).
