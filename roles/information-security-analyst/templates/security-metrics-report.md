---
owner: <role, e.g. Information Security Analyst>
audience: <role, e.g. Head of Security, IT Director>
version: 1.0
last_reviewed: <yyyy-mm-dd>
next_review: <yyyy-mm-dd, 12 months on>
reporting_period: <yyyy-mm>
---

# Monthly security metrics report

A two-page monthly report: the numbers that show whether core hygiene is holding, what moved, and what decisions are needed.

Use when: closing each month. Feeds the quarterly [KPI/KRI dashboard](../../../shared/kpi-kri-dashboard.md) and the [executive risk brief](../../../shared/executive-risk-brief.md).

> Instructions: keep it to what a reader can act on. Every metric has a formula, a source, a target and a status. Show three months of trend minimum. If a number is not measured yet, say "not measured" and give the date it will be. Put decisions needed at the top.

---

## 1. Decisions needed

> Maximum three. Each with an owner and a date.

| # | Decision | Why now | Options | Recommended | Owner | By |
|---|---|---|---|---|---|---|
| 1 | | | | | | |

## 2. Headline

> Three bullets: one good, one bad, one watch.

- Improved:
- Worse:
- Watch:

## 3. Scorecard

Status: 🟢 on target · 🟡 within 10% of target or trend improving · 🔴 off target and not improving

| Metric | Formula | Source | Target | M-2 | M-1 | This month | Status |
|---|---|---|---|---|---|---|---|
| Phishing time to triage (median) | median(triage_start - reported) | Ticket system | Under 30 min | | | | |
| Real-phish dwell time (median) | median(purge_done - first_delivery) | Mail trace + tickets | Under 60 min | | | | |
| Simulation click rate | clicked / delivered | Sim platform | Under 5% | | | | |
| Simulation report rate | reported / delivered | Sim platform | Above 60% | | | | |
| Awareness completion | completed / in scope | LMS | 98% | | | | |
| EDR coverage | healthy sensor / inventory endpoints | EDR + inventory | 99% | | | | |
| Disk encryption | encrypted laptops / laptops | MDM | 100% | | | | |
| MFA coverage (workforce) | MFA-registered enabled users / enabled users | IdP | 100% | | | | |
| Phishing-resistant MFA (admins) | admins with FIDO2/passkey / admins | IdP | 100% | | | | |
| Offboarding within SLA | leavers disabled within SLA / leavers | HR feed + IdP audit | 100% | | | | |
| Critical endpoint vulns past SLA | count open criticals older than 15 days | Vuln scanner | 0 | | | | |
| Inventory accuracy | matched in 3 sources / unique assets | Reconciliation | Above 95% | | | | |

## 4. Events this month

| Type | Count | Escalated to IR | Notable |
|---|---|---|---|
| Phishing reports | | | |
| Confirmed malicious campaigns | | | |
| Suspicious login cases | | | |
| Lost / stolen devices | | | |
| Leavers processed | | | |
| Exceptions raised / expired | | | |

## 5. What changed and why

> One short paragraph per red or amber metric: cause, action, owner, expected date to green.

## 6. Data quality notes

> Anything that makes a number less reliable (log source outage, tool migration, scope change). Readers trust reports that admit limits.

---

## Worked example

> Fictional: Northwind Logistics, November 2026.

### 1. Decisions needed

| # | Decision | Why now | Options | Recommended | Owner | By |
|---|---|---|---|---|---|---|
| 1 | Require phishing-resistant MFA for all finance users | AiTM campaign on 18 Nov captured 2 finance sessions despite app MFA | A: passkeys for finance now; B: wait for company-wide rollout in Q3 | A: 22 users, keys in stock | Head of IT | 15 Dec |
| 2 | Make contractor account renewal conditional on training | Contractors are 61% of non-completions | A: gate in IAM workflow; B: manager reminders | A | IAM Lead | 31 Jan |

### 2. Headline

- Improved: EDR coverage up to 98.9% after 41 kiosk devices were enrolled.
- Worse: offboarding SLA fell to 91%: 6 of 66 leavers disabled late, all from one business unit whose HR records were entered after the last working day.
- Watch: AiTM phishing kits targeting our tenant branding (2 campaigns in November).

### 3. Scorecard (extract)

| Metric | Target | Sep | Oct | Nov | Status |
|---|---|---|---|---|---|
| Phishing time to triage | Under 30 min | 41 | 28 | 22 | 🟢 |
| Real-phish dwell time | Under 60 min | 95 | 71 | 34 | 🟢 |
| Simulation click rate | Under 5% | 9.1% | 7.9% | 6.2% | 🟡 |
| Simulation report rate | Above 60% | 30% | 41% | 52% | 🟡 |
| EDR coverage | 99% | 95.6% | 96.0% | 98.9% | 🟡 |
| Offboarding within SLA | 100% | 97% | 98% | 91% | 🔴 |
| Phishing-resistant MFA (admins) | 100% | 74% | 88% | 100% | 🟢 |

### 5. What changed and why

**Offboarding 91% (red).** Six late disables, all from the Distribution unit, where HR enters leavers after the last day. Action: HR Ops to enter leavers at notice, not at exit; IT to add a daily HR feed check. Owner: HR Ops lead. Expected green: January report.

### 6. Data quality notes

Simulation platform changed sender pool on 4 Nov; click rate for week 1 may be inflated by a filter misconfiguration that delivered the sim to junk for 12% of users (fixed 6 Nov).

---

## Done when

- [ ] Decisions needed are at the top, each with owner and date.
- [ ] Every scorecard row has a formula, source, target and three-month trend.
- [ ] Every red and amber row has a cause and an action in section 5.
- [ ] "Not measured" used honestly where data is missing.
- [ ] Data quality notes added for any outages or changes.
- [ ] Sent to audience and stored with the period in the file name (`metrics-<yyyy-mm>.md`).
