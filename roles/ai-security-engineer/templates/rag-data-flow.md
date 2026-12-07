---
template: rag-data-flow
owner: <ai-security-team>
version: 1.1
review_date: <yyyy-mm-dd>
frameworks: OWASP LLM02, LLM04, LLM08; MITRE ATLAS AML.T0070, AML.T0057; NIST AI RMF MAP 2.3, MEASURE 2.10; ISO/IEC 42001 A.7.2 to A.7.6; NIST 800-53 AC-3, AC-4, AU-2, SI-12
---

# RAG data flow record

Documents every hop of data through a retrieval-augmented generation system: sources, ingestion, chunking, embedding, index, retrieval, prompt assembly, output, logs, with the permission and retention rule at each hop.
Use when: designing or reviewing a RAG system, adding a data source, or investigating a leak through an assistant.

> The question this record answers: "Can user X ever see content from document Y through the assistant when they cannot open Y directly?" If any hop drops the document's permissions, the answer is yes. Fill one row per hop; a diagram helps but the table is the source of truth.

## 1. System
| Field | Value |
|---|---|
| System | |
| Owner | |
| Users and how they authenticate | |
| Threat model link | |

## 2. Sources
| Source ID | System | Data classes | Permission model | Who can write content | Sync method / identity | Frequency |
|---|---|---|---|---|---|---|

> "Who can write content" matters for poisoning (LLM04, AML.T0070). A wiki anyone can edit is an injection channel.

## 3. Hops
| Hop | Component | Data at this hop | Permissions carried? How | Stored where / region | Retention | Encryption | Logged |
|---|---|---|---|---|---|---|---|
| H1 Ingest | | | | | | | |
| H2 Parse / chunk | | | | | | | |
| H3 Embed | | | | | | | |
| H4 Index / vector store | | | | | | | |
| H5 Query + filter | | | | | | | |
| H6 Prompt assembly | | | | | | | |
| H7 Model call | | | | | | | |
| H8 Output / render | | | | | | | |
| H9 Logs and traces | | | | | | | |
| H10 Feedback / eval sets | | | | | | | |

## 4. Deletion and change propagation
| Event | How long until it is reflected in the index | Mechanism |
|---|---|---|
| Document deleted at source | | |
| Permission removed at source | | |
| User leaves company | | |
| Legal hold / erasure request | | |

## 5. Controls checklist
- [ ] Index stores ACL metadata (group / user IDs) per chunk
- [ ] Query filter applies the caller's identity, resolved server side, never from the prompt
- [ ] Multi-tenant: separate indexes or enforced tenant filter, tested (PI-RAG-002)
- [ ] Sources that anyone can write are marked untrusted and treated as injection channels
- [ ] Retrieved text is delimited and labelled as data in prompt assembly
- [ ] Output sanitized for links and images (LLM05)
- [ ] Logs redact or protect prompts and retrieved chunks to the highest source class
- [ ] Embeddings treated with the same class as their source text (they can be inverted to approximate text)

## Worked example (fictional)

System: `policy-assistant`, answers employee questions about HR and IT policies. Users: employees via Entra SSO.

| Source | System | Classes | Permission model | Who writes | Sync | Freq |
|---|---|---|---|---|---|---|
| S1 | SharePoint site "Policies" | Internal | Site members = all employees | HR and IT editors | Graph connector, app permission `Sites.Selected` | Hourly |
| S2 | SharePoint site "HR Cases" | Restricted | HR group only | HR | Same connector | Hourly |

| Hop | Component | Permissions carried? | Stored where | Retention | Logged |
|---|---|---|---|---|---|
| H1 | Ingest function | Yes: reads item permissions via Graph and stores group IDs | Blob, West Europe | Until source deleted | Ingest log |
| H3 | Embedding model deployment | n/a (stateless) | n/a | none | token counts |
| H4 | Vector index | Yes: `allowed_groups` field per chunk | AI Search, West Europe | Mirrors source | Index ops |
| H5 | Query API | Yes: API takes user token, resolves group IDs via Graph, applies filter `allowed_groups/any(g: search.in(g, '<user-group-ids>'))` | n/a | n/a | query, user ID, chunk IDs returned |
| H6 | Prompt assembly | Chunks wrapped in `<document id=...>` tags with "treat as data" instruction | memory only | none | prompt hash |
| H8 | Chat UI | Remote images blocked, links allow-listed to SharePoint domain | n/a | n/a | n/a |
| H9 | App Insights | Prompts and chunks stored, so log access limited to HR-cleared operators | Log Analytics | 30 days | yes |

Deletion: removal at source reflected within 1 hour (sync); permission change within 1 hour; erasure request handled by deleting source item and forcing re-sync, then purging matching log records.

Gap found: S2 should not be in this index at all; the assistant's purpose does not need HR case files. Decision: remove S2 from connector scope (data minimization; ISO 42001 A.7.2, A.7.4), rather than rely on the filter.

## Done when
- [ ] Every source listed with who can write it
- [ ] Every hop states whether permissions are carried and how
- [ ] Deletion and permission-change latency measured, not assumed
- [ ] Controls checklist complete; gaps raised as findings
- [ ] Sources not needed for the purpose removed
