---
title: Executive Status Update
role: incident-responder
type: template
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Executive Status Update

A one-screen update that tells leadership what happened, what it means for the business, and what decisions are needed from them.

Use when: sending scheduled updates during a Sev 1 or Sev 2 incident, at the cadence set in the [incident-response-plan](incident-response-plan.md).

> Write for someone reading on a phone between meetings. Lead with impact and asks. Separate what is confirmed from what is suspected. No jargon, no IOCs, no tool names unless they matter to a decision. Send through the channel counsel approved; mark privileged if counsel says so. Each update replaces the previous one, so repeat anything still true.

## Template

**Subject:** [<SEV>] <case-id> <short name>: update <n>, <yyyy-mm-dd hh:mm> UTC

**Status:** <Investigating | Contained | Eradicating | Recovering | Closed>
**Severity:** <Sev n> (<changed from Sev n because ...> or "unchanged")
**Next update:** <hh:mm UTC>

**Bottom line**
<Two sentences: what is happening and what it means for customers, revenue, operations or obligations.>

**Decisions needed from you**
| Decision | Options | Recommendation | Needed by |
|---|---|---|---|
| | | | |

**What we know (confirmed)**
- <fact>

**What we suspect (not yet confirmed)**
- <hypothesis and how we are testing it>

**Business impact**
| Area | Impact now | Expected |
|---|---|---|
| Customers | | |
| Operations | | |
| Data | | |
| Obligations (contract, regulatory) | Counsel assessing / not applicable | |

**Actions since last update**
- <action, done or in progress>

**Next steps**
- <action> (owner: <role>, by <hh:mm UTC>)

## Worked example

**Subject:** [SEV2] IR-2026-0412 CI credential misuse: update 3, 2026-12-03 22:00 UTC

**Status:** Eradicating
**Severity:** Sev 2 (unchanged)
**Next update:** 2026-12-04 02:00 UTC

**Bottom line**
A deployment credential leaked on a public code site was used to start unauthorized compute in one AWS account. The access was stopped at 14:41 UTC; no customer data access has been found so far and customer services are unaffected.

**Decisions needed from you**
| Decision | Options | Recommendation | Needed by |
|---|---|---|---|
| Pause production deploys until the new pipeline role is live | Pause 12h / continue on manual approvals | Pause 12h | 2026-12-04 06:00 UTC |

**What we know (confirmed)**
- The credential was exposed on 2026-12-01 and first misused on 2026-12-02 at 22:47 UTC.
- The attacker created one extra account and eight compute instances used for cryptocurrency mining.
- Both accounts are blocked and the instances are stopped; disk copies are preserved.

**What we suspect (not yet confirmed)**
- No data was read. We are checking S3 data access logs for the 16h window; result expected by 02:00 UTC.

**Business impact**
| Area | Impact now | Expected |
|---|---|---|
| Customers | None | None if data check is clean |
| Operations | Deploys paused if approved | Resume within 12h |
| Data | No access found yet | Confirm at next update |
| Obligations | Counsel assessing | Decision record after data check |
| Cost | About 1,900 USD unauthorized compute (estimate) | Case raised with provider |

**Actions since last update**
- Inactive status set on both access keys; deny-all policy attached to both users.
- Persistence review complete for IAM users, roles, Lambda and key pairs; one extra user found and blocked.

**Next steps**
- Finish S3 data event review (owner: IR investigator, by 02:00 UTC).
- Replace long-lived key with OIDC federated role for CI (owner: platform lead, by 2026-12-04 16:00 UTC).

## Done when

- [ ] Bottom line is two sentences and states business impact
- [ ] Decisions needed are explicit, with a recommendation and a deadline
- [ ] Confirmed and suspected items are in separate lists
- [ ] No IOCs, internal hostnames or attacker infrastructure details
- [ ] Next update time stated and met
- [ ] Reviewed by counsel before sending when notification is being assessed
