---
template: security-architecture-review
owner: <cloud-security-team>
version: 1.1
review_date: <yyyy-mm-dd>
---

# Cloud security architecture review

Structured review of a new or changed cloud workload design before it is built or before it goes to production.
Use when: a team adopts a new cloud service, builds a new workload handling internal or higher data, opens a new internet entry point, or connects a new third party.

> Run it as a 60 minute working session with the design owner, not an email chain. Fill sections 1-2 from the team's design doc before the session. Write findings as "condition, risk, required change". The reviewer signs off with conditions, not a vague "approved".

## 1. Workload summary
| Field | Value |
|---|---|
| Review ID | SAR-<yyyy>-<nnn> |
| Workload / service | |
| Cloud(s) and regions | |
| Landing zone | |
| Data classes handled | |
| Users / callers | <internal staff, customers, partners, machines> |
| Internet entry points | |
| Third parties | |
| Design doc link | |
| Go-live date | |

## 2. Diagram
> Paste or link a diagram showing trust boundaries, identities, data stores and every network path. Number the flows (F1, F2...) so findings can reference them.

## 3. Review by zone
| Zone | Questions | Answer / evidence | Finding |
|---|---|---|---|
| Identity | Which identity does each component run as? Any secrets or keys? Human admin path and PIM? Cross-tenant or cross-account trust? | | |
| Network | Every inbound path and its control (WAF, private endpoint, API gateway auth)? Egress needs? DNS? | | |
| Data | Where is each data class stored and in which region? Encryption and key owner? Backup, retention, deletion? | | |
| Workload | Compute type, image source, patch owner, runtime protection plan? | | |
| Detection & Response | Which logs, where, retention? Which alerts would fire on misuse of F1..Fn? | | |
| Governance | Compliance scope (PCI, HIPAA, local data law)? Exceptions needed? | | |
| Delivery | IaC repo, PR checks, deploy identity, artifact signing? | | |
| AI Systems | Any model or agent in the path? If yes, attach [AI threat model](../../ai-security-engineer/templates/ai-system-threat-model.md). | | |

## 4. Threats
> Brief STRIDE pass per flow; use the [STRIDE template](../../security-engineer/templates/threat-model-stride.md) for deep application threats. Map cloud threats to ATT&CK where it helps detection.

| Flow | Threat | ATT&CK | Existing control | Gap |
|---|---|---|---|---|

## 5. Findings and conditions
| ID | Condition | Risk | Required change | Must fix before | Owner |
|---|---|---|---|---|---|

## 6. Outcome
Approved / Approved with conditions / Not approved. Re-review trigger: <what change would require a new review>.

## Worked example (fictional)

Workload: `invoice-ingest`, receives supplier invoices (PDF) from partners, extracts fields, stores in Azure SQL, exposes results to internal finance app. Azure, West Europe, landing zone `lz-finance-prod`. Data: confidential (supplier bank details).

Flows: F1 partner upload via Front Door + WAF to Function App; F2 Function writes blob to `stinvoiceraw`; F3 Event Grid triggers parser Function; F4 parser writes to Azure SQL; F5 finance app reads SQL via private endpoint.

| Zone | Answer / evidence | Finding |
|---|---|---|
| Identity | Functions use system-assigned managed identity; partners authenticate with API key in header | SAR-F1 |
| Network | Front Door Premium with WAF managed rules; Function App public endpoint not restricted to Front Door | SAR-F2 |
| Data | SQL TDE with service-managed key; classification requires CMK | SAR-F3 |
| Detection & Response | Function logs to App Insights only, not Log Analytics workspace used by SOC | SAR-F4 |
| Delivery | Bicep in repo with PR checks; deploy SP uses client secret | SAR-F5 |

| ID | Condition | Risk | Required change | Must fix before | Owner |
|---|---|---|---|---|---|
| SAR-F1 | Shared API keys per partner, no rotation | Key leak gives silent upload access (ATT&CK T1078) | Move to OAuth client credentials via Entra External ID or mTLS; interim: per-partner key in Key Vault, 90 day rotation | Prod +90 d | App team |
| SAR-F2 | Function reachable directly, bypassing WAF | WAF bypass | Access restriction to `AzureFrontDoor.Backend` service tag plus `X-Azure-FDID` header check | Go-live | App team |
| SAR-F3 | Service-managed TDE key | Fails data-class rule DP-6 | CMK in Key Vault with purge protection, rotation policy 365 d | Go-live | Platform |
| SAR-F4 | No SOC visibility | Undetected misuse | Diagnostic settings to central workspace; alert on 4xx spike from one partner | Go-live | App team |
| SAR-F5 | Deploy SP with secret | Leak of CI secret | Federated credential for GitHub OIDC | Prod +30 d | Platform |

Outcome: Approved with conditions (F2, F3, F4 before go-live). Re-review trigger: new partner type, new data class, or any public endpoint added.

## Done when
- [ ] Diagram shows trust boundaries and numbered flows
- [ ] Every zone row answered or marked N/A with reason
- [ ] Findings written as condition, risk, required change with owner and deadline
- [ ] Go-live blockers tracked as tickets linked to this review
- [ ] Outcome and re-review trigger recorded
- [ ] Review stored with the design doc
