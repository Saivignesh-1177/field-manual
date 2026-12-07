---
template: on-call-handoff
owner: <on-call-engineer>
version: 1.0
review_date: <yyyy-mm-dd>
---

# On-call handoff

Purpose: pass the pager with everything the next person needs, in under 10 minutes.

Use when: at every shift change (written, then a short call for anything open).

> Instructions: keep it short. Lead with anything still burning. Link, do not paste logs. Never paste secrets, tokens or customer data. If a security concern is open, say so in the first line and name the SOC ticket.

## Handoff

| Field | Value |
|---|---|
| Rotation | |
| From → To (roles or handles) | |
| Shift | <start> to <end> UTC |
| Pages this shift | count (actionable / not) |

### 1. Open right now (top priority)

| Item | State | Next step | Ticket / incident |
|---|---|---|---|

### 2. Watch list (may page)

| What | Why | Signal to watch | Threshold |
|---|---|---|---|

### 3. Pages this shift

| Time | Alert | Actionable? | What was done | Follow-up |
|---|---|---|---|---|

### 4. Changes in flight

| Change | Window | Owner | Rollback ready? |
|---|---|---|---|

### 5. Error budget status (Tier 1)

| Service | Budget remaining | Trend |
|---|---|---|

### 6. Security notes

- Open SOC tickets touching our services:
- Unusual access or traffic seen:
- Any credential used or elevated during the shift (JIT/PIM/break-glass), and confirmed dropped:

### 7. Noise to fix

| Alert | Why noisy | Proposed fix |
|---|---|---|

---

## Worked example (fictional)

| Field | Value |
|---|---|
| Rotation | payments-primary |
| From → To | on-call A → on-call B |
| Shift | Mon 08:00 to Mon 20:00 UTC |
| Pages | 3 (2 actionable / 1 not) |

1. Open right now:

| Item | State | Next step | Ticket |
|---|---|---|---|
| ledger-api p99 latency elevated (1.4 s vs 0.6 s) since 18:30 | mitigated by scaling read replicas 2 → 4; cause unknown | check slow query log after 21:00 batch; page DB on-call if p99 > 2 s | INC-2026-1167 (SEV3) |

2. Watch list: nightly settlement batch 22:00 UTC; it hit DB CPU 85% last night. Page fires at 90% for 10 min.

3. Pages:

| Time | Alert | Actionable | Done | Follow-up |
|---|---|---|---|---|
| 09:14 | SLOFastBurn checkout-api | yes | bad config rolled back | PM draft in progress |
| 13:40 | NodeDiskPressure node-7 | yes | cleared old images, node cordoned then uncordoned | ticket to fix image GC thresholds |
| 16:02 | CertExpiry30d api-internal | no (ticket-level) | none | move this alert to ticket route |

4. Changes in flight: none until Tue 02:00 (egress firewall change, CHG-5530, rollback tested).

5. Budget: checkout-api 58% remaining (down 30% today), ledger-api 91%.

6. Security: used PIM elevation for DB scale-out at 18:35, expired 19:35 (confirmed). SOC ticket SEC-3310 open on login spikes to the partner portal; not ours but shares the WAF.

7. Noise: CertExpiry30d should not page. PR #441 opened.

## Done when

- [ ] Written handoff posted in the rotation channel
- [ ] Incoming on-call acknowledged and asked questions
- [ ] Any open incident has its IC role transferred explicitly
- [ ] Elevated access from the shift confirmed expired

Controls: NIST 800-53 IR-4, IR-5 (incident monitoring), AC-2(2) / AC-6 (temporary elevated access).
