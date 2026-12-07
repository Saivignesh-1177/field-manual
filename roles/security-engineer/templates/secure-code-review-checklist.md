---
template: secure-code-review-checklist
owner: <appsec-team>
version: 2.0
review_date: <yyyy-mm-dd>
frameworks: OWASP ASVS 5.0; OWASP Code Review Guide; CWE Top 25; NIST 800-53 SA-11, SA-11(1), SA-11(4); SSDF PW.7
---

# Secure code review checklist

Checklist for a human security review of a pull request or module, ordered by where real bugs come from.
Use when: a PR touches authentication, authorization, crypto, payments, file handling, deserialization, templating, outbound requests, or is tagged security-sensitive by CODEOWNERS.

> Read the change for data flow, not style. Start at entry points (routes, handlers, consumers), follow user-controlled data to sinks. Mark each item Pass / Fail / N/A. Every Fail becomes a PR comment with CWE, the risky line, and a suggested fix. Scanners run first; this list is for what they miss (authorization, logic, crypto use, race conditions).

## Review record
| Field | Value |
|---|---|
| Review ID | CR-<yyyy>-<nnn> |
| Repo / PR | |
| Commit range | |
| Reviewer role | |
| Risk areas touched | |
| Scanner results reviewed (SAST / SCA / secrets) | yes / no |

## 1. Authorization (most common high-impact bug)
- [ ] Every new endpoint / handler / GraphQL resolver has an explicit authorization check (CWE-862)
- [ ] Object access checks ownership or tenant, not just "is logged in" (CWE-639, API1)
- [ ] Function-level checks for admin / privileged operations (API5)
- [ ] Authorization uses the shared policy layer, not ad hoc `if user.role ==` checks
- [ ] Mass assignment blocked: only allow-listed fields bound from request (CWE-915, API3)
- [ ] Bulk / list endpoints filter by caller's scope before pagination

## 2. Authentication and session
- [ ] Uses the platform auth library; no custom token parsing
- [ ] JWT: algorithm fixed server side, signature verified, `aud`, `iss`, `exp` checked (CWE-347)
- [ ] Session ID rotated at login and privilege change (CWE-384)
- [ ] Password / secret comparisons are constant time (CWE-208)
- [ ] Rate limiting on login, OTP, password reset, token endpoints (CWE-307)

## 3. Injection and output
- [ ] SQL / NoSQL queries parameterized; no string concatenation (CWE-89, CWE-943)
- [ ] No shell invocation with user data; if unavoidable, argument array and no shell (CWE-78)
- [ ] HTML output uses framework escaping; no raw HTML sinks with user data (CWE-79)
- [ ] Server-side templates do not render user-supplied templates (CWE-1336)
- [ ] LDAP / XPath / header / log values encoded for their context (CWE-90, CWE-113, CWE-117)
- [ ] LLM output treated as untrusted input before use in any sink (OWASP LLM05)

## 4. Files, parsing, deserialization
- [ ] File paths built from IDs, or canonicalized and prefix-checked (CWE-22)
- [ ] Uploads: size limit, type checked by content, stored outside web root, served with safe content type (CWE-434)
- [ ] Archive extraction checks entry paths (zip slip, CWE-22) and total size (CWE-409)
- [ ] XML parsers disable external entities and DTDs (CWE-611)
- [ ] No native deserialization of untrusted data (pickle, Java serialization, `BinaryFormatter`, YAML unsafe load) (CWE-502)

## 5. Outbound requests
- [ ] URLs from users validated against an allow-list; private, loopback, link-local and metadata ranges blocked after DNS resolution (CWE-918)
- [ ] Redirects not followed blindly
- [ ] TLS verification not disabled (CWE-295)
- [ ] Timeouts set

## 6. Cryptography and secrets
- [ ] No hard-coded secrets, keys, tokens (CWE-798)
- [ ] Random values for security use come from a CSPRNG (CWE-330, CWE-338)
- [ ] Approved algorithms and modes via the crypto library wrapper; no ECB, no MD5 / SHA-1 for security (CWE-327, CWE-328)
- [ ] Passwords hashed with a slow KDF (Argon2id, scrypt, bcrypt) (CWE-916)
- [ ] Keys come from the key management service, not config files

## 7. Error handling and logging
- [ ] Errors to clients are generic; stack traces only in logs (CWE-209)
- [ ] Security events logged: auth success / failure, authz denial, admin actions, with user and request ID
- [ ] No secrets, tokens, full card numbers or sensitive personal data in logs (CWE-532)
- [ ] Fail closed: exceptions in auth / authz paths deny access (CWE-636)

## 8. Concurrency and business logic
- [ ] State changes that move money or quota are atomic or idempotent (CWE-362)
- [ ] Limits enforced server side (quantities, prices, discounts, trial periods)
- [ ] Multi-step flows cannot skip steps (CWE-841)

## 9. Dependencies and config
- [ ] New dependencies justified, maintained, from the expected registry (typosquatting / hallucinated package names checked)
- [ ] Lockfile updated; versions pinned
- [ ] Debug flags, permissive CORS (`*` with credentials), verbose errors off in prod config (CWE-942)
- [ ] GitHub Actions: third-party actions pinned by SHA; `permissions:` minimal; no `pull_request_target` with checkout of PR code

## Worked example (fictional)

Review CR-2026-311, repo `orders-api`, PR #2481 "add bulk order export". Risk areas: authorization, file generation, outbound.

| Item | Result | Comment |
|---|---|---|
| 1.2 Object access by tenant | Fail | `export_orders(ids)` loads orders by ID list without tenant filter. CWE-639. Fix: `Order.objects.filter(id__in=ids, tenant_id=request.tenant_id)` and return 404 for missing IDs |
| 1.6 Bulk filter before pagination | Pass | |
| 3.3 HTML escaping | N/A | CSV output |
| 3.x CSV injection | Fail | Cells starting with `=`, `+`, `-`, `@` not escaped; spreadsheet formula execution when opened (CWE-1236). Fix: prefix with `'` in the CSV writer helper |
| 4.1 File path | Pass | Temp file via `tempfile.NamedTemporaryFile` |
| 5.1 Outbound URL | Fail | `callback_url` param is fetched when export is ready; no validation. CWE-918. Fix: remove param, use the tenant's registered webhook |
| 7.3 Logs | Pass | Only counts logged |
| 9.1 Dependencies | Pass | No new packages |

Outcome: changes requested; 3 comments on PR with fixes. Re-review passed on commit `<sha>`. Added semgrep rule `orders-unscoped-filter` for `Order.objects.filter(id__in=...)` without `tenant_id`.

## Done when
- [ ] Every section marked Pass / Fail / N/A
- [ ] Each Fail has a PR comment with CWE, location, and fix
- [ ] Re-review done on the fixing commit
- [ ] Recurring patterns turned into a semgrep rule or shared helper
- [ ] Review record linked from the PR
