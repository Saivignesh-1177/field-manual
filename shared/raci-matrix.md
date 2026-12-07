---
owner: <program-owner-role>
version: 1.0
review_date: <yyyy-mm-dd>
process: <process-name>
---

# RACI matrix

Defines who does the work, who answers for it, who must be asked, and who must be told, for one process.

Use when: launching a security process, after a reorg, after an audit finding about unclear ownership, or when two teams each think the other one does a task.

> Rules
> - Exactly one **A** per row. A must be a role with authority to say no and budget to fix it.
> - At least one **R** per row. R and A can be the same role on small teams; write "A/R".
> - Keep **C** small. Every C is a dependency that can slow the task. C means two-way input before the work; I means one-way notice after.
> - Rows are activities (verb + object), not systems. "Approve privileged access" not "PAM".
> - Name roles, not people. Map roles to people in a separate on-call or team directory.
> - Check the matrix: a column full of R is overloaded; a row with no R will not happen; a role with only I may not need to be on the list.

## Matrix
| # | Activity | Role 1 | Role 2 | Role 3 | Role 4 | Role 5 | Evidence produced |
|---|---|---|---|---|---|---|---|

## Escalation
| If | Escalate to | Within |
|---|---|---|

## Review
> Revisit after any org change or annually. Record changes in the version history.

---

## Worked example: user access review (quarterly)

Roles: GRC = grc-analyst, IAM = iam-engineer, APP = application owner, MGR = people manager, SEC = security lead (CISO office), IT = information-security-analyst, AUD = internal audit.

| # | Activity | GRC | IAM | APP | MGR | SEC | IT | AUD | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Define in-scope systems and review cadence | A/R | C | C | | I | | I | Scope list signed |
| 2 | Extract user and entitlement lists from source system | I | A/R | C | | | | | Raw export with timestamp and hash |
| 3 | Validate completeness of extract (count reconciliation) | R | A | | | | | I | Reconciliation sheet |
| 4 | Launch review campaign, assign reviewers | A/R | C | I | I | | | | Campaign record |
| 5 | Certify or revoke each user's access | I | | C | A/R | | | | Reviewer decisions with timestamps |
| 6 | Certify privileged and service accounts | I | C | A/R | | C | | | Decisions |
| 7 | Remove revoked access | I | A/R | C | | | C | | Change tickets, post-removal export |
| 8 | Verify removals took effect | A/R | C | | | | | I | Before/after diff |
| 9 | Chase late reviewers; escalate at day 10 | A/R | | I | I | C | | | Escalation log |
| 10 | Report results and exceptions | R | C | I | | A | | I | Campaign report |
| 11 | Test the control design and operation | C | C | | | I | | A/R | Audit workpaper |

**Escalation** (day counts are suggested defaults, tune to your environment)
| If | Escalate to | Within |
|---|---|---|
| Reviewer has not responded by day 10 | Reviewer's manager, cc SEC | 1 business day |
| Revocation not done by day 15 | IAM lead, then SEC | 2 business days |
| Extract cannot be reconciled | SEC, campaign paused | Same day |

**Check:** Every row has one A. MGR is A only for row 5, which fits their authority. AUD is A only for the independent test, which keeps them independent of the control.

## Done when
- [ ] One A per row, at least one R per row.
- [ ] Every activity starts with a verb.
- [ ] No role is R on more than ~60% of rows unless that is the intent.
- [ ] Control testers (audit) are not R on the activities they test.
- [ ] Evidence column filled for every row that an auditor will sample.
- [ ] Escalation paths have time limits.
- [ ] Each role has agreed to its letters (record the date of agreement).
