---
owner: <system-owner-role>
version: 1.0
review_date: <yyyy-mm-dd>
system: <system-name>
reviewers: <cloud-security-engineer>, <security-engineer>
status: <draft|reviewed|accepted>
---

# Threat model (STRIDE + attack tree)

Structured analysis of how a system can be attacked, which controls stop each path, and what risk is left.

Use when: a new system or service, a new trust boundary (new external integration, new tenant model, new AI agent tool), a change to authN/authZ, a move between environments or clouds, or once a year for crown-jewel systems.

> How to run it
> 1. Time box: 90 minutes for a service, half a day for a platform. Bring the engineer who knows the code, the owner, and security.
> 2. Draw the data flow diagram (DFD) first. Elements: external entities, processes, data stores, data flows, trust boundaries. Number every element.
> 3. Walk STRIDE per element. Not every letter applies to every element type (table below). Skip what does not apply, do not invent threats.
> 4. For the top 1 to 3 attacker goals, draw an attack tree to find the cheapest path.
> 5. Rate each threat with the same 1-5 x 1-5 scale as the risk register so results can move there directly.
> 6. Every threat ends in one of: mitigated (control exists, cite it), action (ticket), accepted (risk owner signs), transferred.

## STRIDE applicability
| Element type | S | T | R | I | D | E |
|---|---|---|---|---|---|---|
| External entity | x | | x | | | |
| Process | x | x | x | x | x | x |
| Data store | | x | x* | x | x | |
| Data flow | | x | | x | x | |

*Repudiation on a data store applies when the store is an audit log.

| Letter | Threat | Property violated | Typical controls |
|---|---|---|---|
| S | Spoofing | Authentication | MFA, mTLS, workload identity, signed tokens |
| T | Tampering | Integrity | Signing, checksums, immutability, input validation, least-privilege write |
| R | Repudiation | Non-repudiation | Tamper-evident logs, user-bound actions, time sync |
| I | Information disclosure | Confidentiality | Encryption, authZ, data minimization, egress control |
| D | Denial of service | Availability | Rate limits, quotas, autoscaling limits, timeouts |
| E | Elevation of privilege | Authorization | Least privilege, sandboxing, authZ on every call |

## 1. Scope and assumptions
| Item | Value |
|---|---|
| In scope | |
| Out of scope | |
| Data classes handled | |
| Assumptions (things we trust and did not test) | |
| Attacker profiles considered | e.g. external unauthenticated, malicious tenant, compromised CI, insider with read access |

## 2. Data flow diagram
> Paste a diagram (Mermaid below works in most Git hosts) and number elements.

## 3. STRIDE table
| ID | Element | STRIDE | Threat (attacker does X to achieve Y) | Existing control (ID) | L | I | Score | Decision | Ticket |
|---|---|---|---|---|---|---|---|---|---|

## 4. Attack tree
> Root = attacker goal. Children = ways to achieve it. Mark OR/AND. Annotate leaves with cost (L/M/H) and whether a control blocks it. The cheapest unblocked path is your top action.

## 5. Results
| Decision | Count | Notes |
|---|---|---|
| Mitigated | | |
| Action | | |
| Accepted | | |

## 6. Sign-off
| Role | Decision | Date |
|---|---|---|

---

## Worked example: "Invoice Assistant" (AI agent that reads invoices and drafts payments)

**Scope.** Web chat front end, an LLM agent with two tools (`read_invoice`, `draft_payment`), invoice blob store, payments API. Payments still need a human approve click. Attackers: external vendor sending a crafted invoice, malicious internal user, compromised model provider.

**DFD**
```mermaid
flowchart LR
  U[1 Finance user] -->|2 HTTPS + SSO| W[3 Web app]
  V[4 External vendor] -->|5 email PDF| B[(6 Invoice store)]
  W -->|7 prompt| A[8 Agent runtime]
  A -->|9 API| M[10 Model provider]
  A -->|11 read_invoice| B
  A -->|12 draft_payment| P[13 Payments API]
  A -->|14 logs| L[(15 Audit log)]
  subgraph TB1 [Trust boundary: tenant VPC]
    W
    A
    B
    L
  end
```

**STRIDE table (excerpt)**
| ID | Element | S/T/R/I/D/E | Threat | Existing control | L | I | Score | Decision | Ticket |
|---|---|---|---|---|---|---|---|---|---|
| T1 | 5 vendor PDF | T | Vendor embeds instructions in invoice text so agent changes payee bank account | None | 4 | 5 | 20 | Action: tool allowlist for payee fields from vendor master only; human approval shows diff vs master | AI-31 |
| T2 | 8 agent | E | Agent calls `draft_payment` with amount above user's approval limit | Payments API enforces user limit server side (AC-6) | 2 | 4 | 8 | Mitigated | |
| T3 | 9 model API | I | Invoice PII sent to model provider retained for training | Contract clause, zero-retention setting enabled | 2 | 3 | 6 | Mitigated, verify yearly | |
| T4 | 1 user | S | Session hijack via stolen cookie | SSO with phishing-resistant MFA, 8h session, token binding | 2 | 4 | 8 | Mitigated | |
| T5 | 15 audit log | R | User denies approving a payment | Log records user ID, prompt, tool call, approval; write-once storage (AU-9) | 1 | 4 | 4 | Mitigated | |
| T6 | 8 agent | D | Very large PDF causes token blowout and cost spike | None | 3 | 2 | 6 | Action: 5 MB / 40 page cap, per-user token budget | AI-32 |
| T7 | 11 read_invoice | I | Prompt asks agent to read another tenant's invoices | Tool uses caller's identity, store enforces tenant prefix | 2 | 5 | 10 | Action: add negative test to CI | AI-33 |

**Attack tree: goal "Pay attacker's bank account"**
```
[OR] Pay attacker account
 |- [AND] Change payee via agent
 |    |- Inject instructions in invoice PDF ............ cost L, NOT blocked (T1)
 |    |- Human approver misses changed account ......... cost M, partly blocked (UI diff planned)
 |- [AND] Compromise finance user
 |    |- Phish credentials .............................. cost M, blocked (phishing-resistant MFA)
 |    |- Approve fraudulent payment ...................... -
 |- [OR] Tamper vendor master data
      |- Insider with write on vendor master ............ cost M, blocked (dual control, CM-5)
      |- SQL injection in vendor admin page ............. cost H, blocked (WAF + parameterized queries)
```
Cheapest unblocked path: prompt injection plus inattentive approver. Action AI-31 is release blocking.

**Results:** Mitigated 4, Action 3 (1 release blocking), Accepted 0.

## Done when
- [ ] DFD has numbered elements and every trust boundary drawn.
- [ ] Every process element walked through all six STRIDE letters; other elements per the applicability table.
- [ ] Each threat is written as "attacker does X to achieve Y", not as a control name.
- [ ] Existing controls cite an ID (NIST SP 800-53, internal standard) and were verified, not assumed.
- [ ] At least one attack tree for the top attacker goal; cheapest unblocked path identified.
- [ ] Every threat has a decision; actions have tickets; accepted threats have a signed exception or risk register entry.
- [ ] Scores 15+ copied to the risk register.
- [ ] Re-review trigger noted (new tool, new data class, new integration).
