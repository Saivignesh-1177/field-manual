---
owner: <ciso-office-or-grc-role>
version: 1.0
review_date: <yyyy-mm-dd>
period: <yyyy-qn or yyyy-mm>
audience: <executive committee|board|risk committee>
---

# Executive one-page risk brief

One page that tells executives where security risk stands, what changed, and exactly which decisions they need to make.

Use when: monthly or quarterly risk reporting, a single risk needs an executive decision (fund, accept, or change scope), or after a significant incident.

> Writing rules
> - One page. If it does not fit, cut detail, not the decision section.
> - Lead with the ask. Executives read the top third.
> - Business language: revenue, customers, regulators, operations. Translate technical terms or drop them.
> - Every risk shown has an owner who is an executive, a trend, and a status against appetite.
> - Use ranges and confidence for numbers you cannot measure exactly. False precision loses credibility.
> - Every decision option shows cost, risk reduction, and what happens if nobody decides.
> - Pull numbers from the KPI/KRI dashboard so they match other reports.

## Template

**Bottom line** (2-3 sentences: overall posture, biggest change, decision needed)

**Decisions needed**
| # | Decision | Options | Recommendation | Needed by |
|---|---|---|---|---|

**Top risks**
| Risk | Business impact if it happens | Score now (1-25) | Trend | Appetite | Executive owner | Treatment status |
|---|---|---|---|---|---|---|

**What changed since last brief**
- 

**Key indicators** (3-5 from the dashboard)
| Indicator | Now | Last period | Target |
|---|---|---|---|

**Incidents and near misses** (one line each)

**Coming up** (audits, regulatory dates, major launches)

---

## Worked example (Q4 2026, executive committee)

**Bottom line.** Posture improved this quarter: phishing-resistant MFA reached 96% and no internet-facing systems carry known exploited flaws past deadline. The largest open exposure is ransomware recovery: our tabletop showed we cannot prove clean backups, and recovery of core finance systems would likely take 5 to 10 days against a 2-day business target. We need a funding decision on immutable backups by 2027-01-15.

**Decisions needed**
| # | Decision | Options | Recommendation | Needed by |
|---|---|---|---|---|
| 1 | Fund immutable, isolated backups for tier-1 systems | A) Fund now: one-off cost in the low six figures plus ~15% yearly run cost; recovery 1-2 days. B) Defer to FY28: no cost now; recovery stays 5-10 days, cyber insurer flagged this at renewal. C) Accept risk formally. | A | 2027-01-15 |
| 2 | Pre-authorize incident commander to isolate business-critical systems during a SEV1 | Yes / No | Yes: tabletop lost 25 min debating authority | 2026-12-20 |

**Top risks**
| Risk | Business impact | Score | Trend | Appetite | Owner | Treatment |
|---|---|---|---|---|---|---|
| R-012 Ransomware disrupts finance and order systems | 5-10 days order backlog; month-end close missed; regulator notice if data stolen | 20 | Flat | Outside | COO | Needs decision 1 |
| R-044 Leaked CI credentials allow code or image tampering | Tampered product release to customers | 6 (was 16) | Down | Within | CTO | OIDC migration 95% done |
| R-061 Admin portals exposed to internet | Account takeover of admin functions | 4 (was 12) | Down | Within | CTO | Closed after CHG-20731 |
| R-078 Staff pasting customer data into unapproved AI tools | Contract breach with 3 enterprise customers; data loss | 12 | Up | Outside | CIO | Approved AI tool rollout Jan; DLP rule in test |

**What changed**
- Phishing-resistant MFA 81% to 96%; remaining gap is factory floor shared devices (plan in Q1).
- New risk R-078 opened after web proxy data showed ~400 users on unapproved AI chat tools.
- SOC 2 Type II period ended 2026-11-30 with 2 exceptions (both access review timeliness), fieldwork in January.

**Key indicators**
| Indicator | Now | Last | Target |
|---|---|---|---|
| Phishing-resistant MFA coverage | 96% | 81% | ≥ 98% |
| Known exploited vulns past 7 days, internet-facing | 0 | 2 | 0 |
| Mean time to contain SEV1-2 (6 mo rolling) | 3.1 h | 5.4 h | ≤ 4 h |
| Overdue risk treatment actions | 18% | 22% | ≤ 10% |

**Incidents.** 1 SEV2 (leaked CI token, no customer impact, closed). 0 SEV1. 1 near miss: vendor invoice fraud attempt stopped by callback check.

**Coming up.** SOC 2 fieldwork Jan 2027. Cyber insurance renewal Mar 2027 (backup question will be asked). AI assistant launch to customers Feb 2027 (tier-1 security review in progress).

## Done when
- [ ] Fits on one page when printed.
- [ ] Bottom line states posture, biggest change, and the ask.
- [ ] Each decision has options with cost, risk effect, and the cost of not deciding, plus a recommendation and a date.
- [ ] Every top risk has an executive owner, a score, a trend, and a status against appetite.
- [ ] Numbers match the KPI/KRI dashboard and risk register for the same date.
- [ ] No unexplained acronyms or tool names.
- [ ] Decisions taken are recorded in minutes and fed back into the risk register.
