---
template: ai-use-policy
owner: <ai-security-team> with <legal>, <privacy>, <grc>
version: 1.0
review_date: <yyyy-mm-dd, annual>
frameworks: NIST AI RMF GOVERN 1.1, GOVERN 1.2, GOVERN 2.2, GOVERN 4.1, MAP 3.5; ISO/IEC 42001 5.2, 7.3, A.2.2, A.2.3, A.9.2, A.9.3, A.9.4; NIST 800-53 PL-4, PL-2
---

# AI use policy (template)

Organization-wide rules for how staff use AI tools and how teams build AI into products, written to be enforced, not just read.
Use when: publishing a first AI policy, replacing a vague one, or aligning policy with ISO/IEC 42001 clause 5.2 and Annex A.2.

> Keep the staff-facing part to two pages. Every rule should point to its enforcement (proxy block, DLP rule, CI gate, review process). Rules with no enforcement are guidance; label them as such. Replace bracketed text; delete instructions before publishing.

## 1. Purpose and scope
This policy covers: (a) use of AI tools by all staff and contractors, (b) AI features built into our products and internal systems, (c) models and AI vendors we buy.

## 2. Roles
| Role | Responsibility |
|---|---|
| AI governance owner | <role>: owns this policy, approves exceptions |
| AI security engineer | Threat models, red teaming, technical enforcement |
| System owners | Register systems, follow the build rules, fix findings |
| All staff | Follow the use rules, report incidents |

## 3. Using AI tools (all staff)

### 3.1 Approved tools
| Tool tier | Examples (fill in) | Allowed data | Enforcement |
|---|---|---|---|
| Approved enterprise | <enterprise assistant with no-training terms, SSO> | Up to <confidential> | SSO only; tenant restrictions |
| Approved limited | <specific tools> | Public and internal only | DLP warn |
| Not approved | Everything else | None | Proxy / CASB block for known AI domains; consumer accounts blocked |

### 3.2 Data rules
| Data class | Enterprise tools | Limited tools | Unapproved tools |
|---|---|---|---|
| Public | Yes | Yes | No |
| Internal | Yes | Yes | No |
| Confidential (customer data, source code, contracts) | Yes | No | No |
| Restricted (credentials, payment data, health data, security secrets) | No, unless the system is approved for it | No | No |

Never paste credentials, keys or tokens into any AI tool. Enforcement: secret patterns in DLP for AI domains.

### 3.3 Output rules
- You are responsible for anything you send, commit or publish, regardless of who or what drafted it.
- AI-generated code goes through the same review, tests and security scans as any code.
- Do not present AI output as verified fact in customer, legal, financial or medical contexts without checking sources.
- Label AI-generated content where law or contract requires it.

### 3.4 Agents and automation
Connecting an AI agent to email, chat, code repos, ticketing or cloud accounts on your behalf needs approval through <request process>. Personal API keys for AI services on company systems are not allowed.

## 4. Building AI into systems (teams)
| Rule | Enforcement |
|---|---|
| Register every AI system in the AI inventory before build | Architecture review gate |
| Threat model before launch and after material change | Launch checklist; [template](ai-system-threat-model.md) |
| Only models on the allowed list; new models need [risk assessment](model-vendor-risk-assessment.md) | Model registry, egress allow-list |
| Model artifacts in safe formats, pinned and scanned | Registry pipeline |
| Consequential actions require human approval | Threat model control, red-team test |
| Retrieval enforces the end user's permissions | Design review, test PI-RAG-002 |
| Injection regression suite in CI | Pipeline gate |
| Prompts, completions and tool calls logged per policy | Logging standard |
| Users told when they interact with AI where required | Product review |

## 5. Buying AI
Vendor contracts must cover: no training on our data, retention limits, region, sub-processor notice, incident notification, audit evidence. Procurement routes AI features in existing SaaS (new AI add-ons) through the same check.

## 6. Incidents
Report suspected AI misuse, data leakage through AI, or unexpected AI actions to <security channel>. Runbooks: [prompt-injection data leak](../runbooks/prompt-injection-data-leak.md), [agent tool abuse](../runbooks/agent-tool-abuse.md), [unsafe model artifact](../runbooks/model-supply-chain-unsafe-pickle.md).

## 7. Exceptions
Through the standard exception process with an expiry, max 180 days.

## 8. Review
Reviewed annually and when laws or major frameworks change. Mapped to ISO/IEC 42001 5.2 (AI policy) and A.2.2 to A.2.4, and NIST AI RMF GOVERN 1.2.

## Worked example (fictional): filled section 3.1 and 3.2 for a 2,000 person software company

| Tool tier | Tools | Allowed data | Enforcement |
|---|---|---|---|
| Approved enterprise | Company assistant (enterprise plan, SSO, no-training clause, 30 day retention); coding assistant in IDE (business plan, telemetry off for code) | Up to confidential, including source code | Entra SSO, tenant restrictions header at proxy, license via group |
| Approved limited | Meeting transcription in the video platform (internal meetings only) | Internal | Disabled for meetings with external guests by policy |
| Not approved | Consumer chatbots, browser AI extensions, AI note-taker bots joining meetings | None | CASB category "Generative AI" blocked except approved apps; browser extension allow-list via MDM; meeting bots blocked by lobby policy |

Data rule example in practice: an engineer may paste a stack trace from the product into the company assistant (confidential, allowed) but not a production database connection string (restricted, blocked by DLP secret pattern on the AI domains).

## Done when
- [ ] Staff-facing part fits on two pages
- [ ] Every rule has an enforcement or is labelled guidance
- [ ] Approved tool list and data rules filled with real tool names
- [ ] Legal, privacy and GRC reviewed; owner and review date set
- [ ] Linked from onboarding and the intranet; acknowledgement tracked if required (PL-4)
- [ ] CASB / proxy / DLP rules match the tables
