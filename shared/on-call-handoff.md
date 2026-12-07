---
owner: <outgoing-on-call-role>
version: 1.0
review_date: <yyyy-mm-dd>
rotation: <rotation-name>
shift: <yyyy-mm-ddThh:mmZ> to <yyyy-mm-ddThh:mmZ>
---

# On-call handoff

What the incoming on-call needs to know in five minutes so nothing open gets dropped between shifts.

Use when: every shift or rotation change for SOC, incident response, platform, or IAM on-call. Fill it in during the last hour of the shift, then do a live 10-minute handoff (call or chat) for anything in "Open" or "Watch".

> Rules
> - The handoff is not done until the incoming person writes "accepted" with a timestamp. Until then, the outgoing person still owns everything.
> - Open incidents: the incident commander role transfers explicitly ("IC is now incoming on-call") or stays with the named IC. Never ambiguous.
> - Put links, not descriptions. Ticket, alert, query, dashboard.
> - Anything you suppressed, muted, or put in a temporary allowlist goes in "Temporary changes" with an expiry. Forgotten suppressions are how real attacks get missed.
> - No secrets in the handoff. Point to the vault path.

## 1. Status at a glance
| Item | Value |
|---|---|
| Overall | green / amber / red |
| Open incidents (SEV) | |
| Alerts in queue, oldest age | |
| Paging health (test page sent and received?) | |
| Tool health (SIEM ingest lag, EDR console, ticketing) | |

## 2. Open
| Ticket | SEV | Summary | Current state | Next action | Owner after handoff | Deadline |
|---|---|---|---|---|---|---|

## 3. Watch
> Things not yet incidents that could become one: suspicious but unconfirmed activity, flaky detections, pending vendor replies, known risky changes scheduled in the next shift.

| Item | Why it matters | What would make it an incident | Link |
|---|---|---|---|

## 4. Temporary changes
| Change (suppression, allowlist, block, disabled rule) | Reason | Made at | Expires | Remove how |
|---|---|---|---|---|

## 5. Scheduled in next shift
| Time (UTC) | Event (change window, pen test, DR test, vendor maintenance) | Expected noise | Contact |
|---|---|---|---|

## 6. Closed this shift
| Ticket | Outcome (true positive / benign / false positive) | Tuning needed? |
|---|---|---|

## 7. Notes for the next shift
> Gotchas, broken runbook steps, access problems.

## 8. Acceptance
| Role | Statement | Timestamp (UTC) |
|---|---|---|
| Outgoing | Handed off | |
| Incoming | Accepted | |

---

## Worked example

```
rotation: SOC tier 2   shift: 2026-12-04T06:00Z to 2026-12-04T14:00Z
```

**1. Status:** amber. 1 open SEV3. Queue: 7 alerts, oldest 22 min. Test page at 13:30Z received. SIEM ingest lag 4 min (normal < 5).

**2. Open**
| Ticket | SEV | Summary | State | Next action | Owner after | Deadline |
|---|---|---|---|---|---|---|
| INC-2026-1188 | SEV3 | Impossible travel + MFA fatigue prompts on finance user `<upn>` | Sessions revoked, password reset, user confirmed they denied prompts | Check mailbox rules and OAuth consents created in last 72 h (query Q-17 link) | Incoming | 16:00Z |

**3. Watch**
| Item | Why | Becomes incident if | Link |
|---|---|---|---|
| 3 failed logins to break-glass account from internal IP | Break-glass should never see attempts | Any success, or attempts from outside the jump host subnet | Alert `<id>` |
| Vendor EDR console slow | Could delay isolation | Isolation command not confirmed within 5 min | Vendor case `<id>` |

**4. Temporary changes**
| Change | Reason | Made | Expires | Remove how |
|---|---|---|---|---|
| Suppressed rule "Mass file download" for service account `<svc-backup>` | Planned backup migration, CHG-20811 | 09:10Z | 2026-12-04T20:00Z | Delete suppression `<rule-id>` in SIEM; ticket reminder set |

**5. Scheduled:** 18:00Z external pen test against `<app-staging>` from IP range `<198.51.100.0/28>`, expect WAF and IDS alerts; contact via pen test channel.

**6. Closed:** 23 alerts. 2 true positive (both phishing, auto-remediated), 19 benign, 2 false positive (rule "Rare admin tool" fires on new IT deployment tool, tuning ticket DET-402).

**7. Notes:** Runbook step 4 in "Suspicious login" points to the old sign-in log table; use the current one (DET-405 open to fix).

**8. Acceptance:** Outgoing handed off 13:52Z. Incoming accepted 14:03Z.

## Done when
- [ ] Every open item has a next action, an owner after handoff, and a deadline.
- [ ] IC ownership for any open incident stated explicitly.
- [ ] Every temporary suppression or allowlist has an expiry and removal step.
- [ ] Scheduled noisy events listed so they are not escalated as attacks (and real attacks are not dismissed as the event).
- [ ] Paging test confirmed this shift.
- [ ] Incoming on-call wrote "accepted" with a timestamp.
