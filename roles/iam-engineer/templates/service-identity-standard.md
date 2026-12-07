---
title: Service identity standard (non-human identities)
owner: <iam-engineering-team>
approver: <ciso-or-delegate>
version: 1.0
effective: <yyyy-mm-dd>
next_review: <yyyy-mm-dd, annual>
classification: internal
---

# Service identity standard (non-human identities)

Purpose: set the rules for every identity that is not a person: service principals, managed identities, IAM roles, workload identities, CI/CD identities, API tokens, and AI agents.
Use when: a team needs a workload to authenticate to anything, during design review, or when cleaning up keys and secrets.

> How to use: section 2 is the decision order engineers follow. Section 3 is the register every non-human identity must have a row in. Anything that cannot meet section 2 gets a [security exception](../../../shared/security-exception.md) with an expiry and a rotation schedule.

Anchors: NIST SP 800-53 IA-4, IA-5, IA-5(1), IA-9, AC-2, AC-6; ISO/IEC 27001:2022 A.5.16, A.5.17, A.8.2; SOC 2 CC6.1, CC6.2; PCI DSS 4.0.1 8.6.1, 8.6.2, 8.6.3; CIS Controls v8 5.5, 5.6.

---

## 1. Rules

1. **Every non-human identity has an owning team** (not a person), a purpose, and a review date. No owner, no identity.
2. **No static credentials when a federated option exists.** Order of preference in section 2.
3. **One identity per workload per environment.** No sharing between prod and non-prod, no sharing between services.
4. **Least privilege, scoped to resources**, not subscription or account wide. No `*` actions on `*` resources. No Graph `Directory.ReadWrite.All` or `RoleManagement.ReadWrite.Directory` without a T0 review.
5. **No interactive sign-in.** Service accounts that are user objects are legacy and on the removal list.
6. **Secrets, where unavoidable,** live in a vault (Key Vault, Secrets Manager, Vault), never in code, pipeline variables, or tickets; max lifetime [90] days for secrets, [12] months for certificates; rotation automated.
7. **Logging:** sign-ins and API calls by service identities flow to the SIEM; identities unused for [90] days are disabled, then deleted after [30] more.
8. **AI agents** get their own identity with scopes listed in the register, a data-reach statement, and a human owner team. Agents act on behalf of a user only through delegated flows that keep the user's own permissions as the ceiling; no agent holds standing write access to identity systems.

## 2. Credential decision order

| Workload runs in | Use | Avoid |
|---|---|---|
| Azure (VM, App Service, Functions, AKS, Container Apps) | Managed identity (user-assigned when shared lifecycle or pre-provisioning needed); AKS: workload identity federation | App registration client secret |
| AWS (EC2, Lambda, ECS) | IAM role via instance profile / execution role / task role | IAM user access keys |
| AWS EKS | EKS Pod Identity or IRSA | Node role used by all pods |
| GCP | Attached service account; GKE Workload Identity Federation | Service account JSON keys |
| GitHub Actions / GitLab CI to cloud | OIDC federation: AWS `AssumeRoleWithWebIdentity`, Entra federated credential, GCP workload identity pool. Trust scoped to repo + branch or environment | Long-lived cloud keys in CI secrets |
| Cross-cloud (AWS workload to Azure, etc.) | Workload identity federation using source cloud token | Copying keys between clouds |
| On-premises or third-party SaaS calling your APIs | Certificate credential (private key in HSM or vault), or IAM Roles Anywhere for AWS | Shared password |
| SaaS API tokens (Okta, GitHub, etc.) | OAuth service app with scoped grants and private key JWT; fine-grained tokens with expiry | Admin-created personal tokens (inherit full admin rights) |

## 3. Service identity register

| ID | Name | Platform | Type | Owner team | Purpose | Permissions (scoped) | Credential type | Credential expiry / rotation | Data class reached | Last used | Review date |
|---|---|---|---|---|---|---|---|---|---|---|---|
| | | | MI / SP / IAM role / IAM user / GCP SA / API token / agent | | | | federated / MI / cert / secret / key | | | | |

## 4. Inventory and check commands (read-only)

```powershell
Connect-MgGraph -Scopes "Application.Read.All","Directory.Read.All","AuditLog.Read.All"
# Apps with client secrets, sorted by expiry
Get-MgApplication -All -Property "id,appId,displayName,passwordCredentials" |
  Where-Object { $_.PasswordCredentials.Count -gt 0 } |
  ForEach-Object { $a=$_; $a.PasswordCredentials | ForEach-Object { [pscustomobject]@{App=$a.DisplayName; AppId=$a.AppId; KeyId=$_.KeyId; Ends=$_.EndDateTime} } } | Sort-Object Ends
# Owners of an app (empty = orphan)
Get-MgApplicationOwner -ApplicationId <app-object-id>
# Federated credentials on an app (CI trust)
Get-MgApplicationFederatedIdentityCredential -ApplicationId <app-object-id> | Select-Object Name, Issuer, Subject
# High-privilege Graph application permissions granted to service principals
Get-MgServicePrincipalAppRoleAssignment -ServicePrincipalId <sp-id> | Select-Object ResourceDisplayName, AppRoleId
```
```bash
aws iam get-credential-report --query Content --output text | base64 -d | awk -F, 'NR==1 || $9=="true" || $14=="true"' | cut -d, -f1,9,10,11,14,15,16   # users with active keys, rotation and last-used columns
aws iam get-role --role-name <role> --query 'Role.AssumeRolePolicyDocument'          # check OIDC trust is scoped (token.actions.githubusercontent.com:sub)
az identity list -o table                                                              # user-assigned managed identities
gcloud iam service-accounts keys list --iam-account <sa-email> --managed-by user        # user-managed keys (should be none)
```

GitHub Actions to AWS trust policy (scoped to repo and environment):
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "Federated": "arn:aws:iam::<account-id>:oidc-provider/token.actions.githubusercontent.com" },
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
        "token.actions.githubusercontent.com:sub": "repo:<org>/<repo>:environment:production"
      }
    }
  }]
}
```

## 5. Metrics

| Metric | Formula | Target |
|---|---|---|
| Static credential share | identities using secrets or keys / all non-human identities | < 10%, falling |
| Orphaned identities | identities with no owner team / all | 0 |
| Secrets past max age | secrets older than 90 days / secrets | 0 |
| Unused identities | enabled identities unused 90 days | 0 at month end |
| Over-scoped CI trust | OIDC trusts with wildcard `sub` / OIDC trusts | 0 |

---

## Worked example: register rows (fictional)

| ID | Name | Platform | Type | Owner | Purpose | Permissions | Credential | Expiry / rotation | Data class | Last used | Review |
|---|---|---|---|---|---|---|---|---|---|---|---|
| NHI-001 | `mi-orders-api-prod` | Azure | User-assigned MI | Orders team | Orders API reads Key Vault and writes to Service Bus | Key Vault Secrets User on `kv-orders-prod`; Service Bus Data Sender on `sb-orders-prod` | Managed identity | n/a | Confidential | 2026-12-06 | 2027-06-01 |
| NHI-002 | `gha-deploy-payments-prod` | AWS | IAM role (OIDC) | Payments platform | GitHub Actions deploy to ECS | ECS update-service on 2 services, ECR push on 1 repo, `iam:PassRole` on task role only | Federated, `sub` = `repo:example-corp/payments:environment:production` | n/a | Internal | 2026-12-05 | 2027-06-01 |
| NHI-003 | `svc-hr-sync` | Entra | Service principal | IAM engineering | HR inbound provisioning writes users | `User.ReadWrite.All` (application) | Certificate in Key Vault | Cert ends 2027-04-30, auto-renew 30 d before | Confidential (HR attributes) | 2026-12-07 | 2027-03-01 |
| NHI-004 | `legacy-backup-svc` | Entra | User object (legacy) | Infrastructure | Backup appliance reads Exchange | Exchange role via exception EXC-2026-031 | Password in vault, rotated monthly | Exception ends 2027-03-31 | Confidential | 2026-12-07 | 2027-01-15 |
| NHI-005 | `agent-support-triage` | Entra + SaaS | Service principal (AI agent) | Support tooling | AI agent reads tickets, drafts replies; cannot send | Ticketing API read + draft scope; no mail send | Certificate | Cert ends 2027-05-31 | Confidential (customer PII) | 2026-12-07 | 2027-03-01 |

---

## Done when

- [ ] Every non-human identity in every platform appears in the register (reconciled by script, not survey).
- [ ] Each row has an owner team and a review date.
- [ ] New workloads use federation or managed identity; any secret has an exception ID.
- [ ] CI OIDC trusts are scoped to repo and branch/environment.
- [ ] Secret and certificate expiry alerting runs 60 days ahead.
- [ ] AI agent identities list scopes and data reach and have no T0 permissions.
