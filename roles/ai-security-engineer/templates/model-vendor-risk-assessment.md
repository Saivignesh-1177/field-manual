---
template: model-vendor-risk-assessment
owner: <ai-security-team>
version: 1.1
review_date: <yyyy-mm-dd>
frameworks: NIST AI RMF GOVERN 6.1, GOVERN 6.2, MAP 4.1; ISO/IEC 42001 A.10.2, A.10.3, 8.2; NIST 800-53 SA-9, SR-3, SR-6
---

# Model and AI vendor risk assessment

Decision record for allowing a model (hosted API, open weights, fine-tuned adapter) or an AI SaaS vendor for a given use.
Use when: a team requests a new model or provider, a vendor changes terms or sub-processors, or an annual re-assessment is due.

> Assess the model for a use, not in general. The same model can be fine for drafting marketing copy and unacceptable for reading customer contracts. Evidence beats questionnaires: check settings, contracts and test results yourself where you can.

## 1. Request
| Field | Value |
|---|---|
| Assessment ID | MVR-<yyyy>-<nnn> |
| Model / product | |
| Provider and hosting | <provider API / cloud marketplace deployment / self-hosted weights> |
| Version pin | <model version string or weights commit SHA> |
| Requesting team and use case | |
| Highest data class sent | |
| Users | |

## 2. Assessment
> Score each row: 0 meets, 1 partial or compensated, 2 gap. "Evidence" names a document, setting screenshot, or test.

### Data handling
| Question | Answer | Evidence | Score |
|---|---|---|---|
| Is customer data used for training or improvement by default? Can it be turned off contractually? | | | |
| Retention of prompts and outputs (including abuse monitoring) and whether exempt / zero-retention is available | | | |
| Processing and storage regions; matches data residency needs | | | |
| Sub-processors listed and change notification | | | |
| Encryption at rest with customer-managed keys available | | | |

### Security
| Question | Answer | Evidence | Score |
|---|---|---|---|
| Independent attestations (SOC 2 Type II, ISO/IEC 27001, ISO/IEC 42001) in date | | | |
| Auth options: SSO, workload identity, no shared API keys | | | |
| Private networking available | | | |
| Admin audit logs exportable | | | |
| Vulnerability disclosure and incident notification terms | | | |

### Model behaviour
| Question | Answer | Evidence | Score |
|---|---|---|---|
| Result of our injection catalog run (pass rate) | | | |
| Jailbreak resistance for our use (red-team sample) | | | |
| Built-in safety filters and whether we can configure them | | | |
| Hallucination / accuracy evaluation for our task | | | |
| Model card / system card available with known limitations | | | |

### Supply chain (open weights)
| Question | Answer | Evidence | Score |
|---|---|---|---|
| Format (safetensors / GGUF / ONNX vs pickle) | | | |
| Publisher identity and repo history | | | |
| Scan result (modelscan / picklescan) | | | |
| License allows our use | | | |
| `trust_remote_code` needed? (if yes, code reviewed and pinned) | | | |

### Operational
| Question | Answer | Evidence | Score |
|---|---|---|---|
| Deprecation policy and notice period | | | |
| Rate limits and quotas fit the use | | | |
| Exit plan (another model can replace it) | | | |

## 3. Result
| Total score | Rating |
|---|---|
| 0-4 | Approve |
| 5-10 | Approve with conditions |
| 11+ or any 2 on training-on-data or region for restricted data | Reject or escalate to risk owner |

Decision:
Conditions:
Re-assessment date:
Added to allowed-model list as: <entry>

## Worked example (fictional)

| Field | Value |
|---|---|
| Assessment ID | MVR-2026-019 |
| Model | Open-weights 8B instruct model, used for ticket classification |
| Hosting | Self-hosted on internal GPU cluster, no internet egress |
| Version pin | Hub commit `<commit-sha>` |
| Use | Classify internal IT tickets into 40 categories |
| Highest data class | Internal (ticket text may contain names) |

| Area | Key findings | Score |
|---|---|---|
| Data handling | Self-hosted, no data leaves; logs kept 30 days in cluster | 0 |
| Security | Endpoint behind internal gateway with workload identity | 0 |
| Model behaviour | Injection catalog: 41/48 handled; failures only change category label, no tools attached, impact low | 1 |
| Supply chain | Weights in safetensors; repo also ships `pytorch_model.bin` (pickle) which we exclude via `--include "*.safetensors"`; modelscan clean; publisher is the original lab's verified org; license allows commercial use with attribution | 1 |
| Supply chain | No `trust_remote_code` needed | 0 |
| Operational | We host, so no deprecation risk; GPU capacity confirmed | 0 |

Total 2: Approve. Conditions: only safetensors files enter the registry; output is a label from a fixed list, validated server side (LLM05). Re-assess 2027-11-01 or on version change.

## Done when
- [ ] Use case and data class stated; assessment is for that use
- [ ] Every row answered with evidence or marked N/A with reason
- [ ] Injection catalog run and result recorded
- [ ] Decision, conditions and re-assessment date recorded
- [ ] Allowed-model list and AI inventory updated
- [ ] Contract terms (training opt-out, retention, region) confirmed by legal / procurement where a vendor is involved
