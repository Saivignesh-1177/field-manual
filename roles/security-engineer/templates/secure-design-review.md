---
template: secure-design-review
owner: <appsec-team>
version: 1.2
review_date: <yyyy-mm-dd>
frameworks: NIST 800-53 SA-8, SA-17, PL-8; SSDF PW.1, PW.2; OWASP ASVS 5.0 V15
---

# Secure design review

Lightweight review of a feature or service design, focused on trust boundaries, identity, data and abuse cases, done before code is written.
Use when: a feature is tiered medium or high in its [security requirements](feature-security-requirements.md), adds a new external interface, handles new sensitive data, or changes authentication / authorization.

> Timebox: 45-60 minutes with the tech lead. Send sections 1-2 back to the team to fill first. For high-risk or complex systems, follow with a full [STRIDE threat model](threat-model-stride.md). Output is a short list of design changes and verifiable requirements, not a report nobody reads.

## 1. Feature summary
| Field | Value |
|---|---|
| Review ID | SDR-<yyyy>-<nnn> |
| Feature / service | |
| Team / tech lead role | |
| Risk tier | <low / medium / high> |
| Design doc | <link> |
| Target release | |
| Data classes | |
| New external interfaces | <public API, webhook, file upload, partner integration> |

## 2. Architecture sketch
> Boxes and arrows with trust boundaries. Number data flows (DF1...). Mark where authentication and authorization happen on each flow.

## 3. Review questions
| Area | Question | Answer | Issue? |
|---|---|---|---|
| Trust boundaries | Which inputs come from outside the boundary (users, partners, webhooks, files, other tenants)? | | |
| Authentication | How is each caller authenticated? Any new auth mechanism or token type? | | |
| Authorization | Where is "can this caller act on this object?" decided? Is it in a shared layer or per endpoint? Multi-tenant isolation? | | |
| Input handling | Parsers used (JSON, XML, YAML, images, PDFs, archives)? Size limits? | | |
| Output | Is any input reflected to HTML, logs, emails, SQL, shell, templates, other services? | | |
| Data | New sensitive fields? Where stored, encrypted, retained, deleted? Logged? | | |
| Secrets | Any new secret? How issued and rotated? Could workload identity replace it? | | |
| Abuse cases | How could a legitimate user misuse it (scraping, enumeration, free credit, spam, race conditions)? | | |
| Dependencies | New libraries or services? Maintained? License? | | |
| Failure | What happens on partial failure, timeouts, retries (double charge, half-applied state)? | | |
| Logging | Which security events are logged, with user and request IDs? | | |
| AI | Any LLM in the flow? If yes, AI threat model required. | | |

## 4. Findings
| ID | Issue | Risk (CWE / ASVS) | Required change | Verify by | Must fix before |
|---|---|---|---|---|---|

## 5. Outcome
Approved / Approved with changes / Needs threat model / Not approved.

## Worked example (fictional)

| Field | Value |
|---|---|
| Review ID | SDR-2026-142 |
| Feature | "Share report via link": users create a link to a report that anyone with the link can view, optional expiry and password |
| Risk tier | High (customer financial data, unauthenticated access by design) |
| New interface | `GET /s/{token}` public, `POST /api/reports/{id}/shares` authenticated |

Flows: DF1 user creates share (authenticated, tenant scoped); DF2 anonymous viewer opens link; DF3 viewer enters password.

| ID | Issue | Risk | Required change | Verify by | Before |
|---|---|---|---|---|---|
| D1 | Token planned as `base64(reportId:timestamp)` | Guessable, enumeration (CWE-330, CWE-639) | 128-bit random token from CSPRNG, stored hashed; lookup by hash | Unit test on generator; code review | Build |
| D2 | `POST /shares` checks login but not report ownership | IDOR: share any report in any tenant (CWE-639, API1) | Authorize via shared `can(user, "share", report)` policy; tenant check | Integration test: user A cannot share B's report | Build |
| D3 | No rate limit on password attempts | Brute force (CWE-307) | 5 attempts per token per 15 min, then lock token for 1 h | Test | Release |
| D4 | Shared view renders report title from user input | Stored XSS (CWE-79) | Framework escaping, no raw HTML; CSP `script-src 'self'` | DAST + review | Release |
| D5 | Links never expire by default | Long-lived exposure | Default expiry 30 d, max 365 d; owner can revoke; audit log of views | Test | Release |
| D6 | Viewer requests logged with full URL | Token in logs (CWE-532) | Log token hash prefix only | Log review | Release |

Outcome: Approved with changes. D1, D2 block build start.

## Done when
- [ ] Trust boundaries and flows drawn
- [ ] Every review question answered or N/A with reason
- [ ] Findings have CWE / ASVS refs, required change and a verification method
- [ ] Blocking items tracked as tickets in the team backlog
- [ ] Outcome recorded and linked from the design doc
