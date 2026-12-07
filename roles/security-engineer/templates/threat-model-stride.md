---
template: threat-model-stride
owner: <appsec-team>
version: 1.3
review_date: <yyyy-mm-dd>
frameworks: STRIDE; NIST 800-53 RA-3, SA-11(2), SA-8; SSDF PW.1.1; MITRE ATT&CK (for detection mapping); CWE
---

# Threat model (STRIDE)

Element-by-element STRIDE threat model of a service or system with ranked threats, mitigations and tests.
Use when: a high-risk service is designed or significantly changed, the secure design review says "needs threat model", or before a pentest so the scope follows real risk.

> Four questions drive it: what are we building, what can go wrong, what are we doing about it, did we do a good job. Use a data flow diagram (DFD) with numbered elements. Apply STRIDE per element type: external entities (S, R), processes (S, T, R, I, D, E), data stores (T, R, I, D), data flows (T, I, D). Stop listing threats once each element has its plausible ones; quality beats volume.

## 1. Scope
| Field | Value |
|---|---|
| TM ID | TM-<yyyy>-<nnn> |
| System | |
| Version / commit of design | |
| In scope | |
| Out of scope (and who covers it) | |
| Assumptions | |
| Participants (roles) | |

## 2. Data flow diagram
> Embed or link the DFD. Number elements: E (external entity), P (process), DS (data store), DF (data flow). Draw trust boundaries as TB1, TB2.

| ID | Element | Type | Trust boundary crossed | Notes |
|---|---|---|---|---|

## 3. Assets
| Asset | Class | Why an attacker wants it |
|---|---|---|

## 4. Threats
> Risk = likelihood (1-5) x impact (1-5). Status: open / mitigated / accepted / transferred.

| ID | Element | STRIDE | Threat | CWE | ATT&CK (if detection relevant) | L | I | Risk | Mitigation | Status | Test / evidence |
|---|---|---|---|---|---|---|---|---|---|---|---|

STRIDE prompts:
| Letter | Property violated | Ask |
|---|---|---|
| S Spoofing | Authentication | Can someone act as another user, service or component? |
| T Tampering | Integrity | Can data in transit, at rest, or in a request be changed without detection? |
| R Repudiation | Non-repudiation | Can someone deny an action because logs are missing or forgeable? |
| I Information disclosure | Confidentiality | Can data leak through responses, errors, logs, side channels, caches? |
| D Denial of service | Availability | Can one caller exhaust CPU, memory, connections, queue, money? |
| E Elevation of privilege | Authorization | Can someone gain rights they were not granted (role, tenant, admin, code exec)? |

## 5. Mitigation plan
| Threat IDs | Mitigation | Owner | Ticket | Due |
|---|---|---|---|---|

## 6. Validation
> How each high and critical mitigation is proven: unit / integration test, semgrep rule, DAST check, pentest objective.

## 7. Review
| Role | Sign-off | Date |
|---|---|---|

Re-model trigger: <new external interface, new data class, auth change, new tenant model>.

## Worked example (fictional)

Scope: `payments-webhook` service that receives payment status callbacks from a payment provider and updates orders. Out of scope: the provider itself (vendor assessment), order UI.

| ID | Element | Type | Boundary |
|---|---|---|---|
| E1 | Payment provider | External entity | TB1 internet |
| DF1 | Webhook POST `/webhooks/payments` | Flow | TB1 |
| P1 | Webhook handler | Process | |
| DF2 | Handler to orders DB | Flow | TB2 app to data |
| DS1 | Orders DB | Data store | |
| DS2 | Webhook event log | Data store | |
| E2 | Ops engineer | External entity | TB3 admin |

Assets: order paid status (money moves on it), customer PII in payload, webhook signing secret.

| ID | Element | STRIDE | Threat | CWE | ATT&CK | L | I | Risk | Mitigation | Status | Test |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | DF1 / P1 | S | Attacker posts forged "paid" event; order ships without payment | CWE-345 | T1190 | 4 | 5 | 20 | Verify HMAC signature over raw body with constant-time compare; reject if missing | Mitigated | Unit test with bad and missing signature; semgrep rule for `==` on signatures |
| T2 | DF1 | T | Replay of a captured genuine event to flip a refunded order back to paid | CWE-294 | | 3 | 4 | 12 | Check signed timestamp within 5 min; store event IDs, reject duplicates | Mitigated | Integration test: replay returns 200 no-op and no state change |
| T3 | P1 | E | Event for order in tenant A updates order in tenant B because lookup uses provider reference only | CWE-639 | | 2 | 5 | 10 | Look up by provider reference plus merchant account ID; verify amount and currency match order | Open | Test case with cross-tenant reference |
| T4 | P1 | D | Flood of large bodies exhausts workers | CWE-770 | T1499 | 3 | 3 | 9 | Body size limit 64 KB; rate limit per source; queue with back-pressure | Mitigated | Load test |
| T5 | DS2 | I | Event log stores full payload with PII, readable by all engineers | CWE-532 | | 4 | 3 | 12 | Store minimal fields; PII fields hashed; access via role | Open | Log sample review |
| T6 | P1 | R | Order status change cannot be traced to a specific event | CWE-778 | | 3 | 3 | 9 | Store event ID, signature verification result, and previous status in audit table | Mitigated | Audit query |
| T7 | E2 | E | Ops engineer can replay events from admin tool against prod without approval | CWE-284 | T1078 | 2 | 4 | 8 | Admin replay requires second approver; logged | Accepted until Q2 | Exception EXC-2026-051 |
| T8 | P1 | I | Error responses echo stack traces to provider (and to attackers probing) | CWE-209 | | 3 | 2 | 6 | Generic error body; detail only in logs | Mitigated | DAST check |

Validation: T1 and T2 covered by tests in `webhook_test.py`; T3 is pentest objective O2 in the next engagement.

## Done when
- [ ] DFD with numbered elements and trust boundaries
- [ ] Every element considered against its STRIDE letters
- [ ] Each threat has CWE, risk score, mitigation and status
- [ ] High and critical threats have a test or evidence, not just a mitigation sentence
- [ ] Accepted threats have an exception ID and risk owner
- [ ] Re-model triggers recorded; TM stored with the service code (`docs/threat-model.md`)
