---
owner: <role, e.g. Information Security Analyst>
version: 1.0
last_reviewed: <yyyy-mm-dd>
next_review: <yyyy-mm-dd, 12 months on>
record_retention: <per records policy, e.g. 3 years>
---

# Phishing triage record

One record per reported message or, once linked, per campaign. Captures what was seen, what was decided, and what was done, so the next analyst or an auditor can follow it without asking.

Use when: working any user-reported or filter-flagged suspicious message. Pair with [runbooks/phishing-report.md](../runbooks/phishing-report.md).

> Instructions: fill top to bottom while working, not after. Times in UTC. Never paste live malicious URLs as clickable links: defang them (`hxxps://bad[.]example/login`). Attach the original as .eml or .msg into the case, not into chat.

---

## 1. Intake

| Field | Value |
|---|---|
| Case ID | <ticket-id> |
| Reported at (UTC) | <yyyy-mm-dd hh:mm> |
| Reported by | <reporter user ID or "filter"> |
| Report channel | Report button / forwarded mail / service desk / filter alert |
| Network message ID | <id> |
| Linked campaign ID | <campaign-id or "new"> |
| Analyst | <analyst role or ID> |

## 2. Message facts

| Field | Value |
|---|---|
| From (display / address) | <"Display" sender@contoso.example> |
| Reply-To | <address or "same"> |
| Return-Path | <address> |
| Subject | <subject> |
| Received (first delivery, UTC) | <time> |
| Originating IP | <ip> |
| SPF / DKIM / DMARC | <pass/fail/none each> |
| URLs (defanged) | <list> |
| Attachments (name, SHA256) | <list> |
| Lure type | Credential harvest / malware / payment fraud / callback (phone) / QR code / gift card / extortion / spam |

## 3. Analysis

> State what you checked and what it showed. "Looks bad" is not analysis.

| Check | Result | Tool |
|---|---|---|
| Sender domain age and reputation | <e.g. registered 3 days ago> | <reputation service> |
| URL detonation in sandbox | <landing page description, credential form Y/N> | <sandbox> |
| Attachment detonation | <behaviour> | <sandbox> |
| Lookalike of our brand or a supplier | <Y/N, which> | Manual |
| Seen in threat intel | <Y/N, source> | <TI platform> |
| Similar reports in last 7 days | <count> | Ticket search |

**Verdict:** Malicious / Suspicious (treat as malicious) / Spam / Simulation / Legitimate (false report)

**Confidence:** High / Medium / Low, because <one line>.

## 4. Scope

| Measure | Count | Query or source |
|---|---|---|
| Recipients | <n> | <query reference> |
| Delivered to inbox | <n> | |
| Opened (if known) | <n> | |
| Clicked URL | <n> | UrlClickEvents / proxy logs |
| Submitted credentials (confirmed or suspected) | <n> | Sign-in logs, user interview |
| Opened attachment / executed | <n> | EDR |
| Replied | <n> | Message trace of replies to sender |

## 5. Actions taken

| Time (UTC) | Action | Target | By | Reversible? | Evidence ref |
|---|---|---|---|---|---|
| | Content search created | <search name> | | n/a | |
| | Purge (soft delete) | <n> messages | | Yes (Recoverable Items) | |
| | Sender / domain / URL blocked | <entries> | | Yes | |
| | Sessions revoked, password reset | <users> | | No | |
| | Device isolated | <device> | | Yes | |
| | Escalated to incident response | <ticket> | | n/a | |

## 6. Escalation check

> Tick any that apply. One tick means escalate to Incident Responder now.

- [ ] Any user entered credentials and the account has admin or finance roles.
- [ ] Any user executed an attachment or enabled macros.
- [ ] Any sign-in from attacker infrastructure succeeded.
- [ ] Payment was made or bank details were changed.
- [ ] More than 50 recipients clicked, or the campaign targets executives specifically.
- [ ] Message came from a real internal or supplier account (account takeover upstream).

## 7. Closure

| Field | Value |
|---|---|
| Closed at (UTC) | |
| Dwell time (purge completed minus first delivery) | <minutes> |
| Reporter thanked | Y/N |
| Filter tuning request raised | <ticket or n/a> |
| Lessons / detection gap | <one line> |

---

## Worked example

> Fictional data. Organisation domain contoso.example.

**Intake.** Case PHI-2026-0412. Reported 2026-11-18 09:42 UTC via report button by a finance user. Network message ID `a1b2c3d4-...`. New campaign, CMP-2026-031.

**Message facts.** From "Contoso Payroll" `payroll@contoso-hr-portal[.]example`. Reply-To same. Return-Path `bounce@mailer-xyz[.]example`. Subject "Action required: confirm your December payslip". First delivery 09:21 UTC. SPF pass (for the lookalike domain), DKIM pass (lookalike), DMARC none. URL `hxxps://contoso-hr-portal[.]example/sso/login`. No attachment. Lure: credential harvest.

**Analysis.** Domain registered 2 days earlier. Sandbox shows a cloned Entra sign-in page with our tenant branding pulled from the public branding endpoint, posts to `/collect.php`, then proxies to the real login (adversary-in-the-middle kit pattern). Not in TI feeds yet. Four other reports in 20 minutes.

Verdict: Malicious, high confidence, because of a new lookalike domain hosting an AiTM page that mimics our branding.

**Scope.** 312 recipients, 298 delivered to inbox, 11 clicked (UrlClickEvents), 2 suspected credential submissions (sign-ins from 203.0.113.45 for two users at 09:33 and 09:37), 0 attachments, 0 replies.

**Actions.**

| Time | Action | Target | Reversible |
|---|---|---|---|
| 09:51 | Content search `phish-PHI-2026-0412`, 298 items | All mailboxes | n/a |
| 09:55 | Purge soft delete | 298 | Yes |
| 09:56 | Block domain and URL, 30 days | `contoso-hr-portal[.]example` | Yes |
| 10:02 | Revoke sessions, reset passwords, review MFA methods | 2 users | No |
| 10:05 | One user had a new authenticator app added at 09:38: removed | 1 user | No |
| 10:06 | Escalated: successful AiTM sign-in plus method added | IR-2026-077 | n/a |

**Escalation check.** Ticked: successful sign-in from attacker IP. Handed to Incident Responder at 10:06 with this record attached.

**Closure.** Closed 11:30 for the triage part. Dwell time 34 minutes. Reporter thanked. Filter tuning request: block newly registered domains in mail flow for 30 days (FLT-118). Detection gap: no alert fired on the MFA method added from a new IP; raised to detection engineering.

---

## Done when

- [ ] Verdict and confidence stated with a reason.
- [ ] Scope counts filled from queries, not estimates.
- [ ] Every action has a time, target and reversibility note.
- [ ] Escalation check completed; if any box ticked, IR ticket linked.
- [ ] Indicators added to block lists with expiry.
- [ ] Reporter thanked.
- [ ] Detection or filter gap raised as its own ticket.
