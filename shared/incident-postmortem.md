---
owner: <incident-commander-role>
version: 1.0
review_date: <yyyy-mm-dd>
incident_id: <INC-yyyy-nnnn>
severity: <SEV1|SEV2|SEV3|SEV4>
status: <draft|in-review|final>
---

# Incident postmortem

Blameless record of what happened, why the defenses let it happen, and the actions that stop a repeat.

Use when: any SEV1 or SEV2 security incident, any SEV3 with a cause seen before, any incident with regulatory or customer notification, or any near miss a responder thinks will happen again.

> Rules for the author
> - Draft within 5 business days of containment. Review meeting within 10. Final within 15. (Suggested defaults, tune to your environment.)
> - Blameless means you describe decisions and the information available at the time, not people's character. Use roles ("on-call SRE"), never names.
> - Every claim in the timeline needs a source: log query, ticket, chat timestamp. Put the reference in the Source column.
> - Timestamps in UTC, ISO 8601.
> - Action items must have an owner role, a due date, and a ticket. "Be more careful" is not an action.

## 1. Summary
> Three to five sentences a VP can read in 30 seconds: what happened, impact, root cause class, status.

## 2. Impact
| Dimension | Value | How measured |
|---|---|---|
| Systems affected | | |
| Data affected (class, record count) | | |
| Customers / users affected | | |
| Service downtime | | |
| Financial (direct, estimated) | | |
| Regulatory / contractual notification | yes/no, which, deadline | |

## 3. Key times and metrics
| Milestone | Timestamp (UTC) | Interval |
|---|---|---|
| T0 first malicious/faulty action | | |
| Detected (first alert or report) | | MTTD = detected - T0 |
| Acknowledged by responder | | MTTA = ack - detected |
| Contained | | MTTC = contained - detected |
| Eradicated | | |
| Recovered (normal service) | | MTTR = recovered - detected |
| Postmortem final | | |

## 4. Timeline
| Time (UTC) | Event | Actor (role/system) | Source |
|---|---|---|---|

## 5. Detection
> How did we find out? If an external party or customer told us, say so. Which detection should have fired earlier and why did it not?

## 6. Root cause and contributing factors
> Use "5 whys" or a causal tree. Separate the trigger (what started it) from the root cause (why the defenses allowed it) from contributing factors (what made it worse or slower). Tag each by zone.

| # | Factor | Type (root / contributing / trigger) | Zone | Control that failed or was missing (ID) |
|---|---|---|---|---|

## 7. What went well
## 8. What went poorly
## 9. Where we got lucky
> Things that limited damage by chance. These are hidden risks: each usually becomes an action item.

## 10. Action items
| ID | Action | Type (prevent / detect / respond / process) | Owner role | Due | Ticket | Status |
|---|---|---|---|---|---|---|

## 11. Follow-ups outside this team
> Risk register entries, policy changes, exceptions raised, notifications sent.

## 12. Sign-off
| Role | Decision | Date |
|---|---|---|
| Incident commander | | |
| System owner | | |
| Security lead | | |

---

## Worked example

```
incident_id: INC-2026-0412   severity: SEV2   status: final
```

**1. Summary.** A CI/CD deploy token with write access to the production artifact registry was committed to a public fork of an internal library. An unknown party used it 41 minutes later to pull 3 private images. No images were pushed or altered. Root cause class: long-lived static credential in a pipeline that supported OIDC federation. Status: closed, 6 of 7 actions done.

**2. Impact**
| Dimension | Value | How measured |
|---|---|---|
| Systems affected | Artifact registry `<registry-name>`, 3 repositories | Registry audit log |
| Data affected | 3 container images (internal code, no customer data, 2 embedded config files with non-secret endpoints) | Image layer review |
| Customers affected | 0 | No customer data in images |
| Service downtime | 0 min (token rotation caused 12 min failed deploys, no user impact) | CI dashboard |
| Financial | ~ 30 engineer-hours | Timesheets |
| Notification | Not required; legal confirmed on 2026-04-14 | Ticket LEGAL-221 |

**3. Key times**
| Milestone | Timestamp | Interval |
|---|---|---|
| T0 token pushed to public fork | 2026-04-12T09:02Z | |
| First unauthorized pull | 2026-04-12T09:43Z | |
| Detected (secret scanning partner alert) | 2026-04-12T10:15Z | MTTD 73 min |
| Acknowledged | 2026-04-12T10:21Z | MTTA 6 min |
| Contained (token revoked) | 2026-04-12T10:38Z | MTTC 23 min |
| Eradicated (all pipeline tokens rotated, fork removed) | 2026-04-12T16:10Z | |
| Recovered | 2026-04-12T10:50Z | MTTR 35 min |

**4. Timeline (excerpt)**
| Time (UTC) | Event | Actor | Source |
|---|---|---|---|
| 09:02 | Developer pushes branch with `.env.ci` to personal public fork | Developer workstation | Git host audit log |
| 09:43 | Pull of `svc-billing:1.18` from IP `<203.0.113.x>` | Unknown | Registry audit log, query Q1 |
| 10:15 | Secret scanning alert to security mailbox | Git host | Alert ID `<id>` |
| 10:21 | SOC on-call acknowledges, opens INC | SOC analyst | Pager |
| 10:38 | Token revoked; registry denies further pulls | DevOps on-call | Registry admin log |
| 11:30 | Scope confirmed: 3 pulls, 0 pushes | Incident responder | Query Q2 |

**6. Root cause**
| # | Factor | Type | Zone | Control |
|---|---|---|---|---|
| 1 | Pipeline used a static token; OIDC federation available but not adopted | Root | Delivery | NIST SP 800-53 IA-5, SC-12 |
| 2 | `.env.ci` not in `.gitignore` template | Trigger | Delivery | SA-15 |
| 3 | Org allowed forking of internal repos to personal namespaces | Contributing | Identity | AC-20 |
| 4 | Registry pulls from new IPs not alerted | Contributing | Detection & Response | SI-4 |

**9. Lucky.** The token lacked delete scope only because of an old misconfiguration. Pulled images held no customer data by chance, not by design.

**10. Actions**
| ID | Action | Type | Owner | Due | Ticket | Status |
|---|---|---|---|---|---|---|
| A1 | Move all pipelines to OIDC federation; ban static registry tokens via policy | Prevent | devops-engineer | 2026-05-30 | SEC-881 | Done |
| A2 | Disable forking of internal repos to personal accounts | Prevent | iam-engineer | 2026-04-19 | SEC-882 | Done |
| A3 | Pre-commit secret scanning in repo template | Prevent | security-engineer | 2026-05-10 | SEC-883 | Done |
| A4 | Detection: registry pull from ASN not in allowlist | Detect | detection-engineer | 2026-05-03 | SEC-884 | Done |
| A5 | Max token lifetime 24h for remaining non-OIDC cases | Prevent | devops-engineer | 2026-06-15 | SEC-885 | Open |
| A6 | Add "public fork exposure" scenario to next tabletop | Process | incident-responder | 2026-07-01 | SEC-886 | Done |
| A7 | Risk register entry R-044 updated, residual 6 | Process | grc-analyst | 2026-04-30 | GRC-112 | Done |

## Done when
- [ ] Summary readable by a non-engineer in under a minute.
- [ ] All four intervals (MTTD, MTTA, MTTC, MTTR) computed from sourced timestamps.
- [ ] Every timeline row has a source.
- [ ] Root cause names a failed or missing control with a control ID.
- [ ] "Where we got lucky" has at least one item, each tracked as an action or accepted risk.
- [ ] Every action has owner role, due date, ticket. At least one prevent and one detect action for SEV1/SEV2.
- [ ] Risk register updated; notification decision recorded with legal.
- [ ] No personal names, credentials, or raw customer data in the document.
- [ ] Sign-offs collected; review date set for action follow-up (30 days).
