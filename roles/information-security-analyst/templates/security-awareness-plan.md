---
owner: <role, e.g. Information Security Analyst>
approver: <role, e.g. Head of Security>
version: 1.0
last_reviewed: <yyyy-mm-dd>
next_review: <yyyy-mm-dd, 12 months on>
classification: Internal
---

# Security awareness plan

A 12-month plan that sets who gets trained on what, how behaviour is measured, and what changes when the numbers move.

Use when: building or refreshing the annual awareness programme, or when an auditor asks for evidence of AT-2 / A.6.3 / PCI 12.6.

> Instructions: fill every section. Delete the blockquotes before publishing. Base topics on incidents and near misses from the last 12 months, not on a vendor's default catalogue. Measure behaviour (reporting, MFA adoption, sharing hygiene), not only completion.

---

## 1. Scope and audiences

> List every population. Contractors and new joiners are the groups most often missed.

| Audience | Headcount | Required content | Delivery | Deadline |
|---|---|---|---|---|
| All workforce (employees + contractors with accounts) | <n> | Baseline module | LMS | Within 30 days of joining, then annually |
| New joiners | <n per month> | Baseline + 15 min live intro | Onboarding session | Day 5 |
| Privileged users (admins, engineers with prod access) | <n> | Admin hygiene, phishing-resistant MFA, break-glass rules | Live, 45 min | Annually |
| Finance and payments | <n> | Payment fraud, invoice redirection, verification callbacks | Live + simulation | Twice a year |
| Developers | <n> | Secrets handling, dependency risk, secure review | Workshop | Annually |
| Executives and assistants | <n> | Targeted phishing, travel, deepfake voice and video requests | 1:1 briefing | Annually |
| Staff handling cardholder data | <n> | PCI-specific content | LMS | Annually and on hire |

## 2. Control mapping

> Map once so audit evidence is obvious. IDs only.

| Requirement | Reference |
|---|---|
| Role-based and general awareness training | NIST SP 800-53 AT-2, AT-3; ISO/IEC 27001:2022 A.6.3 |
| Training records kept | NIST SP 800-53 AT-4 |
| Awareness programme for cardholder data environments, including phishing and social engineering | PCI DSS 4.0.1 12.6.1, 12.6.2, 12.6.3, 12.6.3.1 |
| Workforce security awareness (healthcare) | HIPAA 45 CFR 164.308(a)(5) |
| Communication of security responsibilities | SOC 2 TSC CC2.2 |

## 3. Topic calendar

> One theme per month. Tie each to something that actually happened or is seasonal (tax season, holidays, annual bonus letters).

| Month | Theme | Why this month | Content | Simulation |
|---|---|---|---|---|
| Jan | Password managers and MFA | New year account resets | 5 min video, intranet post | Credential harvest: "MFA re-enrolment required" |
| Feb | Payment and invoice fraud | Supplier contract renewals | Finance live session | Vendor bank-detail change |
| Mar | Reporting: how and why | Q1 report rate dip | Report button walkthrough | None (report drive month) |
| Apr | Tax and HR lures | Tax season | Short post | HR "payslip correction" |
| May | Data sharing and public links | Public links found in review | Guide to sharing settings | None |
| Jun | AI assistants: what can be pasted | New AI tool rollout | FAQ + approved tools list | None |
| Jul | Travel and lost devices | Holiday travel | Lost device checklist | QR-code lure |
| Aug | Developer secrets | Secret scanning findings | Workshop | None |
| Sep | Social engineering by phone and chat | Service desk impersonation attempts | Service desk script refresh | Teams/Slack external message lure |
| Oct | Awareness month | Industry focus | Live Q&A, quiz | Mixed difficulty campaign |
| Nov | Shopping and delivery lures | Peak season | Short post | Parcel delivery notice |
| Dec | Annual baseline module | Year-end compliance | LMS module | None |

## 4. Phishing simulation rules

> Agree these with HR and works council or employee representatives before the first send.

Frequencies, mixes and thresholds in sections 4 and 5 are suggested defaults, tune to your environment.

- Frequency: one per month per user maximum, randomised send times.
- Difficulty mix per quarter: 50% easy, 35% medium, 15% hard.
- Never use: real bonus or layoff lures, health scares, real customer names, threats of discipline.
- Clicking leads to a short teachable page, not a "you failed" page.
- Results reported by department and role, never by named individual to anyone outside security and the person's own coaching conversation.
- Repeat clickers (3 or more in 6 months): private coaching, not discipline, unless policy says otherwise and HR agrees.
- Simulation sender domains and IPs allowed in the mail filter via the advanced delivery policy so they do not distort real filter metrics.

## 5. Metrics and targets

| Metric | Formula | Baseline | 12-month target |
|---|---|---|---|
| Completion | completed / in-scope by due date | <x%> | 98% |
| Simulation click rate | clicked / delivered | <x%> | Under 5% |
| Simulation report rate | reported / delivered | <x%> | Above 60% |
| Real phish report rate | user reports confirmed malicious / confirmed malicious delivered | <x%> | Above 30% |
| Time to first report | median(first report - first delivery) | <x min> | Under 10 min |
| MFA phishing-resistant adoption (admins) | admins with FIDO2 or platform passkey / admins | <x%> | 100% |

## 6. Budget and tooling

| Item | Tool / vendor | Annual cost | Owner |
|---|---|---|---|
| LMS content | <platform> | <amount> | <role> |
| Simulation platform | <platform> | <amount> | <role> |
| Live sessions | Internal | Staff time | <role> |

## 7. Review triggers

Revise this plan outside the annual cycle when: a real incident involved a human-factor failure, a new tool with new data-handling risk rolls out, or a metric misses target two quarters running.

---

## Worked example

> Fictional organisation: Northwind Logistics, 1,450 workforce, Microsoft 365, payments run by a 22-person finance team.

**Scope.** 1,450 workforce including 210 contractors. New joiners average 40 per month. 95 privileged users. 22 finance. 180 developers. 14 executives and 6 assistants.

**Baseline (from last year).** Completion 81% by deadline. Simulation click rate 11.2%, report rate 23%. Two real invoice-redirection attempts reached finance, one payment of a fictional amount was stopped by the bank.

**Choices made because of the baseline.**
- Finance gets two live sessions and two targeted simulations a year (Feb and Aug), and a hard rule: bank-detail changes are verified by calling the number already on file, never the number in the mail.
- March is a "report drive" month with no simulation: the goal is to raise report rate, which was the weakest number.
- Contractors were 40% of last year's non-completions; contractor completion is now a condition in the account extension process.

**Quarter 1 results (fictional).**

| Metric | Baseline | Q1 | Target | Note |
|---|---|---|---|---|
| Completion | 81% | 93% | 98% | Contractor gate not yet live |
| Click rate | 11.2% | 7.9% | Under 5% | Jan MFA lure was the hardest |
| Report rate | 23% | 41% | Above 60% | Report button added to mobile client in Feb |
| Time to first report | 34 min | 12 min | Under 10 min | |

**Decision taken:** extend the mobile report button rollout to shared mailboxes; move the contractor gate to Q2 deliverables with IAM as owner.

---

## Done when

- [ ] Every audience in section 1 has a headcount source and a deadline.
- [ ] Each month has a theme tied to a reason, not just a topic.
- [ ] Simulation rules agreed in writing with HR (and employee representatives where required).
- [ ] Metrics have baselines, formulas and targets; data source named.
- [ ] Control mapping checked against current framework versions.
- [ ] Plan approved, version and next review date set.
- [ ] Training records retained per AT-4 for the retention period in the records policy.
