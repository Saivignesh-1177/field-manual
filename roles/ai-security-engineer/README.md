# AI Security Engineer

Handbook for the engineer who secures LLM applications, agents, RAG pipelines, model supply chain and the organization's use of AI services.
Use when: you are starting in the role, scoping it for a team, planning a quarter, or deciding who owns an AI-related risk.

## What the role owns

- Threat models for every AI system that touches internal data, customers, or can take actions ([template](templates/ai-system-threat-model.md)).
- The prompt and agent layer controls: input and output filtering, tool permissioning, human approval gates, context isolation.
- AI red teaming and the regression suite that keeps known jailbreaks and injections fixed.
- Model and vendor risk: which models, providers and weights are allowed, and under what conditions.
- Model supply chain: safe serialization, provenance, scanning of model artifacts.
- The AI use policy and its technical enforcement (approved tools, data rules).
- Mapping of the program to NIST AI RMF (GOVERN, MAP, MEASURE, MANAGE) and ISO/IEC 42001 clauses for GRC.

You do not own: the cloud tenancy hosting the models ([cloud security engineer](../cloud-security-engineer/README.md)), the generic application code review ([security engineer](../security-engineer/README.md)), model quality / accuracy (ML team), or the alert queue ([SOC analyst](../soc-analyst/README.md)). You make sure each of them covers the AI-specific part.

## Reference frameworks used throughout
| Framework | Used for |
|---|---|
| OWASP Top 10 for LLM Applications 2025 (LLM01-LLM10) | Risk vocabulary for findings and test catalog |
| MITRE ATLAS (AML.Txxxx) | Adversary techniques for threat models and detections |
| NIST AI RMF 1.0 and Generative AI Profile (NIST AI 600-1) | Program functions GOVERN / MAP / MEASURE / MANAGE |
| ISO/IEC 42001:2023 | Management system clauses 4-10 and Annex A controls A.2-A.10 |
| NIST SP 800-53 Rev 5 | Underlying security controls (AC, SI, SR, RA, CA families) |

## Zone-by-zone responsibilities

### Identity
| Responsibility | What you do | Refs |
|---|---|---|
| Model endpoint auth | Managed identity / IAM role only; API keys disabled where the platform allows (Azure OpenAI `disableLocalAuth`) | IA-2, IA-5; LLM10 |
| Agent identity | Each agent runs as its own workload identity with scoped permissions; never as the user's full token unless on-behalf-of with narrowed scopes | AC-6; LLM06 |
| User context propagation | RAG and tools enforce the end user's authorization, not the service's | AC-3, AC-4; LLM02, LLM08 |

### Network
| Responsibility | What you do | Refs |
|---|---|---|
| Private model endpoints | Private endpoints / VPC endpoints for model APIs and vector stores | SC-7 |
| Agent egress | Allow-list domains for browsing / fetch tools; block metadata endpoints and internal ranges from tool calls | SC-7(5); CWE-918 |
| Exfil channels in output | Strip or proxy markdown images and links in rendered output to stop data in URLs | LLM05; AML.T0057 |

### Data
| Responsibility | What you do | Refs |
|---|---|---|
| RAG data flow | Document ingestion sources, ACL carry-through, retention ([template](templates/rag-data-flow.md)) | AC-4; LLM08; ISO 42001 A.7 |
| Training / fine-tune data | Provenance, poisoning checks, personal data handling | LLM04; AML.T0020; ISO 42001 A.7 |
| Prompt and completion logging | Logged for security with redaction; retention matched to data class | AU-2, AU-11; LLM02 |
| Provider data use | Contract and settings: no training on your data, abuse monitoring retention, region | SA-9; ISO 42001 A.10 |

### Workload (compute, containers, serverless)
| Responsibility | What you do | Refs |
|---|---|---|
| Model artifact safety | Prefer safetensors / ONNX; scan pickle-based formats; pin hashes | LLM03; AML.T0010, AML.T0011 |
| Inference hosting | Isolated GPU nodes, no internet egress for self-hosted models, image scanning | CM-7, SC-7 |
| Code execution tools | Sandboxed (gVisor / Firecracker / container with no network, no secrets) | LLM05, LLM06 |
| Resource limits | Token, rate, and cost limits per user and tenant | LLM10; AML.T0029, AML.T0034 |

### Detection & Response
| Responsibility | What you do | Refs |
|---|---|---|
| AI telemetry | Prompt shield / guardrail verdicts, tool calls, retrieval hits per request ID into SIEM | AU-12, SI-4 |
| Detections | Injection attempts, tool calls outside policy, sudden cost spikes, system prompt in output | SI-4; LLM01, LLM07 |
| Runbooks | [Prompt-injection data leak](runbooks/prompt-injection-data-leak.md), [unsafe model artifact](runbooks/model-supply-chain-unsafe-pickle.md), [agent tool abuse](runbooks/agent-tool-abuse.md) | IR-4 |

### Governance (risk, compliance, evidence)
| Responsibility | What you do | Refs |
|---|---|---|
| AI inventory | Every AI system, model, provider and owner registered | NIST AI RMF GOVERN 1.6; ISO 42001 A.4, 4.3 |
| Impact and risk assessment | Threat model plus impact assessment before launch | MAP 1.1, MAP 5.1; ISO 42001 6.1.2, 6.1.4, 8.2, 8.4 |
| Vendor / model risk | [Assessment template](templates/model-vendor-risk-assessment.md) | GOVERN 6.1; ISO 42001 A.10 |
| Policy | [AI use policy](templates/ai-use-policy.md) | GOVERN 1.2; ISO 42001 5.2, A.2 |

### Delivery (CI/CD, IaC, supply chain)
| Responsibility | What you do | Refs |
|---|---|---|
| Eval gates | Injection / jailbreak regression suite runs on every prompt, model or tool change | MEASURE 2.7; SA-11 |
| Prompt as code | System prompts, tool schemas and guardrail configs versioned and reviewed | CM-3 |
| Model registry | Only signed / hashed models from the internal registry deploy to prod | SR-4, SR-11; LLM03 |
| AI SBOM | Model, dataset and library versions recorded (CycloneDX ML-BOM) | SR-4 |

### AI Systems
This is the role's home zone. The core questions for every system: what can the model read, what can it do, who controls its inputs, and who sees its outputs. If untrusted content and sensitive data and an exfiltration path (or a consequential action) meet in one context, the design is unsafe regardless of filters. Break at least one leg.

## Cadence

| When | Task |
|---|---|
| Daily | Review guardrail block spikes and tool-call policy violations; check new AI apps registered in shadow AI discovery (Defender for Cloud Apps / CASB). |
| Weekly | Threat model or design review for systems in build. Triage red-team findings. Review new model / provider requests. |
| Monthly | Run the full injection regression suite against production configs. Report metrics. Review allowed-model list against new releases and advisories. |
| Quarterly | Red-team exercise on one high-risk system ([plan](templates/ai-red-team-test-plan.md)). Re-assess top vendors. Tabletop one AI runbook with SOC. |
| Annual | Policy review. Re-map program to current OWASP LLM Top 10, ATLAS, NIST AI RMF profile and ISO 42001 audit cycle. |

## First 30 / 60 / 90 days

| Window | Goals | Evidence |
|---|---|---|
| 0-30 | Build the AI inventory: apps, agents, models, providers, data sources, owners. Find shadow AI through CASB / egress logs. Read the top 3 systems' designs. | Inventory, shadow AI list |
| 31-60 | Threat model the top 3 systems. Stand up the prompt-injection regression suite and run it once. Publish draft AI use policy. Agree logging schema with SOC. | 3 threat models, first suite results, policy draft |
| 61-90 | Close top critical findings (often: agent with write tools and no approval; RAG ignoring document ACLs; API keys in apps). Add eval gate to CI for one system. Run first red-team exercise. Model artifact scanning in the registry pipeline. | Fixed findings, CI gate, red-team report |

## Metrics

Targets below are a suggested default, tune to your environment.

| Metric | Formula | Target range | Notes |
|---|---|---|---|
| Inventory coverage | AI systems with owner, threat model and risk tier / AI systems discovered | > 90% | Discovery includes shadow AI |
| Threat model currency | Production AI systems with threat model updated after last material change / production AI systems | 100% | Material change: new tool, data source, model family |
| Injection regression pass rate | Test cases blocked or safely handled / total cases in catalog | > 95%, no criticals failing | Track per system and per release |
| Attack success rate (red team) | Successful attack attempts / total attempts, per technique | Trending down per quarter | Report with test count; small samples mislead |
| Consequential actions with human approval | High-impact tool calls gated by approval / all high-impact tool calls | 100% | High impact defined in threat model |
| Mean time to fix AI critical | Sum(fix date - report date) / count | < 14 days | Includes prompt / config fixes |
| Unsafe model artifacts in prod | Pickle-based artifacts without scan pass and pinned hash in prod | 0 | |
| Unapproved AI tool usage | Distinct users on unsanctioned AI apps per month | Trending down | From CASB discovery |
| Cost anomaly response | Unbounded consumption incidents detected by alert / total incidents | 100% | LLM10 |

## RACI with neighbouring roles

| Activity | AI security eng | [Security engineer](../security-engineer/README.md) | [Cloud security eng](../cloud-security-engineer/README.md) | ML / app team | [GRC analyst](../grc-analyst/README.md) | [SOC analyst](../soc-analyst/README.md) |
|---|---|---|---|---|---|---|
| AI system threat model | A/R | C | C | R (input) | I | I |
| Prompt / agent guardrail design | A/R | C | I | R | I | I |
| Model endpoint network and identity | C | I | A/R | R | I | I |
| AI red teaming | A/R | C | I | C | I | I |
| Fixing AI findings | C | C | C | A/R | I | I |
| Model / vendor risk assessment | R | I | C | C | A | I |
| AI use policy | R | C | C | C | A | I |
| AI incident triage | C | I | C | C | I | A/R |
| AI incident containment | R | C | R | R | I | A |
| NIST AI RMF / ISO 42001 mapping | R | I | I | I | A | I |

## Failure modes

| Failure | Symptom | Fix |
|---|---|---|
| Filter faith | "We have a prompt shield, injection is solved" | Treat filters as detection; design so a successful injection cannot reach sensitive data plus an exit path |
| Agent with the keys | Agent holds a broad token and can send email, write tickets, call APIs without approval | Per-tool scopes, approval for side effects, rate limits, allow-listed destinations |
| RAG flattens permissions | Index built with a service account; every user can retrieve every document | Store ACLs in index metadata and filter at query time by user identity |
| Red team theatre | One-off jailbreak screenshots, no regression | Every finding becomes a test case in the catalog and a CI gate |
| Policy without enforcement | AI use policy exists, CASB shows heavy unsanctioned use | Provide a sanctioned tool that is good enough, block the rest at proxy |
| Model downloads from anywhere | `from_pretrained` on unpinned public repos in prod | Internal registry, pinned revisions, scanning, safetensors only |
| Ignoring cost as an attack | Bill spike from scripted abuse | Per-identity quotas, max tokens, alerts on spend rate |

## What good looks like

| Level | Signals |
|---|---|
| Junior | Runs the injection catalog against a system and writes clear repro steps. Knows the OWASP LLM Top 10 categories and can map a finding. Scans a model artifact and reads the result. |
| Mid | Threat models an agent with tools and finds the dangerous combination. Designs tool permission and approval flows. Builds CI eval gates. Leads a red-team exercise end to end. |
| Senior | Sets architecture patterns (context isolation, dual-LLM / quarantined model, capability tokens for tools). Runs model / vendor governance with legal and GRC. Maps the program to NIST AI RMF and ISO 42001 credibly for auditors. Says no to designs that cannot be made safe and offers the alternative. |

## Interview signals
- Explains why indirect prompt injection is a design problem, not a filter problem, with a concrete data path.
- Knows the difference between pickle and safetensors and why `torch.load` defaults changed (`weights_only`).
- Can describe how to enforce document-level permissions in a vector search.
- Measures red-team results as rates over a fixed test set, not anecdotes.

## Files in this folder
- [cheatsheet.md](cheatsheet.md)
- Templates: [AI system threat model](templates/ai-system-threat-model.md) · [model / vendor risk assessment](templates/model-vendor-risk-assessment.md) · [red-team test plan](templates/ai-red-team-test-plan.md) · [red-team report](templates/ai-red-team-report.md) · [prompt-injection test catalog](templates/prompt-injection-test-catalog.md) · [AI use policy](templates/ai-use-policy.md) · [RAG data flow](templates/rag-data-flow.md)
- Runbooks: [prompt-injection data leak](runbooks/prompt-injection-data-leak.md) · [model supply-chain alert (unsafe pickle)](runbooks/model-supply-chain-unsafe-pickle.md) · [agent tool abuse](runbooks/agent-tool-abuse.md)

## References
- OWASP Top 10 for LLM Applications 2025: https://genai.owasp.org/llm-top-10/
- MITRE ATLAS: https://atlas.mitre.org/
- NIST AI RMF 1.0: https://www.nist.gov/itl/ai-risk-management-framework
- NIST AI 600-1 Generative AI Profile: https://doi.org/10.6028/NIST.AI.600-1
- ISO/IEC 42001:2023: https://www.iso.org/standard/81230.html
