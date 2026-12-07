---
template: secrets-management-standard
owner: <security-engineering> with <devops-platform-team>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Secrets management standard

Purpose: where secrets live, who can read them, how long they live, and how they are rotated, for applications and pipelines.

Use when: introducing a new secret, onboarding a service, reviewing a pipeline, or after a leak.

> Instructions: the best secret is the one you do not have. Before storing a credential, check whether workload identity (OIDC, managed identity, IAM role, GCP service account impersonation) can replace it. Fill section 5 (inventory) per service.

## 1. Order of preference

| Rank | Method | Example |
|---|---|---|
| 1 | No secret: workload identity / federation | GitHub OIDC → AWS role; AKS workload identity → Key Vault; GKE Workload Identity Federation |
| 2 | Short-lived dynamic secret | Vault database secrets engine, IAM auth tokens for RDS / Entra auth for Azure SQL |
| 3 | Static secret in a managed store with automatic rotation | Secrets Manager rotation Lambda, Key Vault with rotation policy (keys) / Event Grid near-expiry (secrets) |
| 4 | Static secret in a managed store with manual rotation and expiry | third-party API key in Secret Manager with expiry label |
| Never | Code, image layers, CI variables in plaintext, tags, wiki, chat, tickets | |

## 2. Rules

*Numbers below are suggested defaults, tune to your environment.*

| ID | Rule |
|---|---|
| SEC-01 | Secrets stored only in the approved stores: <Key Vault / Secrets Manager / Secret Manager / Vault> and CI encrypted secrets for bootstrapping |
| SEC-02 | Each secret has an owner (team), purpose, consumers, expiry or rotation period, and data class |
| SEC-03 | Access by identity, not by shared credential; read access granted to the consuming workload identity only |
| SEC-04 | Rotation period: privileged/infra ≤ 90 days, other ≤ 180 days, or automatic; certificates per PKI policy |
| SEC-05 | Separate secrets per environment; prod secrets not readable from non-prod identities |
| SEC-06 | Secret read events logged and retained; alerts on reads from unexpected identities |
| SEC-07 | Push protection and history scanning on all repos; detected secret = incident (rotate first) |
| SEC-08 | Stores have soft delete / purge protection; deletion requires second person in prod |
| SEC-09 | Apps fetch at startup or via CSI driver/agent; no secrets baked into images or in Terraform state where avoidable |
| SEC-10 | Break-glass secrets in a separate vault with alerting on every read |

## 3. Leak response (summary)

1. Revoke or rotate the secret (do this first, minutes matter).
2. Check provider audit logs for use between leak time and revocation.
3. Remove from source/history if needed (after rotation, rewriting history is cleanup, not containment).
4. Record in incident log. Runbook: `../runbooks/rotate-ci-secret.md`.

## 4. Pipeline specifics

- CI systems hold only what cannot be federated (e.g. a third-party SaaS token).
- Environment-scoped secrets for prod, behind protected environments.
- Never echo secrets; avoid passing them as CLI arguments (visible in process lists); prefer env vars or files with 0600.
- Masking is a safety net, not a control: transformed secrets (base64, JSON-escaped) are not masked.

## 5. Inventory (per service)

| Secret name | Store / path | Type | Owner | Consumers (identity) | Rotation | Last rotated | Expires | Data class |
|---|---|---|---|---|---|---|---|---|

---

## Worked example (fictional)

Service `invoice-api` on AKS, Azure SQL, sends PDFs through a third-party mail API.

| Secret | Store | Type | Owner | Consumers | Rotation | Last | Expires | Class |
|---|---|---|---|---|---|---|---|---|
| (none) DB access | n/a | Entra auth via workload identity `id-invoice-api-prod` | Invoicing | AKS SA `invoice-api` in ns `invoicing` | n/a | n/a | n/a | restricted |
| `mail-api-key` | `kv-invoicing-prod/mail-api-key` | static API key | Invoicing | `id-invoice-api-prod` (Key Vault Secrets User on this secret only) | 90 days, manual, Event Grid `SecretNearExpiry` → ticket | 2026-10-02 | 2026-12-31 | confidential |
| `AZURE_*` for deploy | none | GitHub OIDC federated credential, subject `repo:<org>/invoice-api:environment:production` | DevOps | release workflow | n/a | n/a | n/a | n/a |

Changes made at onboarding: removed SQL admin password from the Helm values file (moved to Entra auth); rotated it after removal because it was in git history for 14 months; enabled Key Vault diagnostic logs to Sentinel with an alert on `SecretGet` from any identity other than `id-invoice-api-prod`.

## Done when

- [ ] Every secret for the service is in the inventory with owner and rotation
- [ ] Each one has been challenged against rank 1 (can it be removed?)
- [ ] Read logging and alerts on
- [ ] Rotation runbook tested at least once

Controls: NIST 800-53 IA-5, IA-5(7) (no embedded unencrypted static authenticators), SC-12, SC-28, AC-6, AU-2. CIS Controls v8 3.11, 16.x. OWASP Secrets Management Cheat Sheet.
