---
template: feature-security-requirements
owner: <appsec-team>
version: 1.1
review_date: <yyyy-mm-dd>
frameworks: OWASP ASVS 5.0 (L1-L3); NIST 800-53 SA-4, SA-8, SA-15; SSDF PO.1, PW.1
---

# Security requirements per feature

Short, testable security requirements for one feature, chosen by risk tier, so the team builds them in and QA can verify them.
Use when: a feature enters refinement / planning. Product or the tech lead fills section 1; security reviews tier and adds requirements.

> Keep it short. Ten precise requirements beat sixty generic ones. Each requirement has an acceptance test written like a user story criterion. ASVS 5.0 chapters give the source; cite chapter (V-number) rather than copying text. Tier decides if a [design review](secure-design-review.md) or [threat model](threat-model-stride.md) is needed.

## 1. Feature profile (team fills)
| Question | Answer |
|---|---|
| Feature / epic | |
| Does it add or change an external endpoint, webhook, or file upload? | |
| Does it handle personal, payment, health, credentials or customer confidential data? | |
| Does it change login, session, roles, permissions, or tenant boundaries? | |
| Does it call external services or fetch URLs? | |
| Does it use an LLM or agent? | |
| Does it move money, credits, quota, or entitlements? | |

## 2. Risk tier
| Tier | Rule | Required activities |
|---|---|---|
| Low | All answers "no" | Standard CI scans; checklist below for any "yes" items that appear later |
| Medium | 1-2 "yes", none on auth / money | Requirements below + security sign-off on PR for listed areas |
| High | Any "yes" on auth, money, LLM, or 3+ "yes" | Design review (+ threat model if new service), requirements, targeted test before release |

Tier chosen:  ASVS level target: <L1 / L2 / L3>

## 3. Requirements
| ID | Requirement | ASVS 5.0 chapter / CWE | Acceptance test | Status |
|---|---|---|---|---|

Requirement library (pick, then make specific):
| Area | Typical requirement |
|---|---|
| Authorization | Every object read / write checks the caller's tenant and ownership in the shared policy layer |
| Authentication | New endpoints require authentication unless explicitly listed public in this document |
| Input | Request schema validated (types, lengths, enums); unknown fields rejected |
| Output | User content rendered with framework escaping; no raw HTML |
| Files | Upload size ≤ <n> MB, type allow-list by content, stored in private bucket, served via signed URL with ≤ <n> min expiry |
| Outbound | Only allow-listed hosts; private ranges blocked |
| Data | New sensitive fields classified, encrypted at rest by platform, excluded from logs, deleted with account |
| Rate limits | Per user and per IP limits on new endpoints, documented numbers |
| Logging | Security events (auth, authz denial, admin action) logged with user ID and request ID |
| Abuse | Limits on business actions (invites per day, exports per hour) |
| LLM | AI threat model completed; injection catalog tests pass |

## 4. Verification
| How | Owner |
|---|---|
| Unit / integration tests for each requirement with an acceptance test | Dev team |
| SAST / SCA / secret gates green | CI |
| DAST baseline on staging for new endpoints | AppSec |
| Manual targeted test (high tier) | AppSec |

## Worked example (fictional)

Feature: "Team invites by email link" in a B2B SaaS.

| Question | Answer |
|---|---|
| External endpoint | Yes: `POST /api/invites`, `GET /invite/{token}` |
| Sensitive data | Invitee email (personal data) |
| Changes roles / tenants | Yes: joining a tenant with a role |
| External calls | Email provider |
| LLM | No |
| Money | Indirect: seats are billed |

Tier: High (touches tenant membership). ASVS target L2. Design review SDR-2026-155 scheduled.

| ID | Requirement | Ref | Acceptance test | Status |
|---|---|---|---|---|
| R1 | Only tenant admins can create invites; role in invite cannot exceed inviter's role | V8; CWE-269 | Editor calling `POST /api/invites` gets 403; admin inviting as owner gets 400 | Open |
| R2 | Invite token is 128-bit CSPRNG, single use, expires in 7 days, stored hashed | V7, V11; CWE-330 | Token reuse returns 410; expired returns 410; DB holds hash only | Open |
| R3 | Accepting an invite binds to the email in the invite; signed-in user with a different email cannot accept | V8; CWE-639 | User B opening A's link sees "sign in as A's email" and cannot join | Open |
| R4 | Max 50 invites per tenant per day, 5 per minute per user | V2 (business logic limits); CWE-770 | 51st invite returns 429 | Open |
| R5 | Invite emails use a fixed template; inviter-supplied message escaped and limited to 300 chars, no links | V1; CWE-79 | Message with `<a href>` renders as text | Open |
| R6 | Seat count checked atomically at acceptance | V2; CWE-362 | Parallel acceptance test does not exceed seat limit | Open |
| R7 | Audit log: invite created, revoked, accepted with actor, target email hash, role | V16; AU-2 | Events visible in tenant audit log | Open |

## Done when
- [ ] Feature profile answered by the team
- [ ] Tier and ASVS level recorded; design review booked if high
- [ ] Each requirement specific to this feature with an acceptance test
- [ ] Requirements copied into the epic as acceptance criteria
- [ ] Verification owners assigned; status updated before release
