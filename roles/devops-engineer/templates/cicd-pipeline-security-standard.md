---
template: cicd-pipeline-security-standard
owner: <devops-platform-team> with <security-engineering>
version: 1.0
review_date: <yyyy-mm-dd>
---

# CI/CD pipeline security standard

Purpose: the minimum security rules every pipeline must meet, with a level system so teams know what to do next.

Use when: onboarding a repo to CI/CD, reviewing a workflow PR, or auditing the delivery estate.

> Instructions: copy this into your platform docs, set the "applies to" scope, and fill section 6 (exceptions) per repo. Each rule has an ID so PR reviews and scanners can cite it. Levels are cumulative. Tier 1 services must meet Level 2 within 90 days of adoption.

## 1. Scope

| Field | Value |
|---|---|
| Applies to | all repos in `<org>` that build or deploy to any non-sandbox environment |
| CI systems | GitHub Actions / GitLab CI / Azure Pipelines / other |
| Enforcement | org rulesets, required workflows, scanner gates |

## 2. Rules

### Source

| ID | Rule | Level | Check |
|---|---|---|---|
| SRC-01 | Default branch protected: PR required, ≥1 approval, no force push, no deletion | 1 | ruleset API |
| SRC-02 | CODEOWNERS covers `.github/`, IaC and deploy config; owner review required | 1 | ruleset |
| SRC-03 | Secret scanning with push protection on | 1 | repo settings |
| SRC-04 | Signed commits required on default branch | 2 | ruleset |
| SRC-05 | Admins cannot bypass rules except via audited break-glass | 2 | ruleset bypass list |

### Pipeline definition

| ID | Rule | Level | Check |
|---|---|---|---|
| PIPE-01 | Top-level `permissions:` set; default `contents: read`; jobs add only what they need | 1 | zizmor / grep |
| PIPE-02 | Third-party actions pinned to full commit SHA with version comment | 1 | grep / Scorecard Pinned-Dependencies |
| PIPE-03 | No `${{ github.event.* }}` user-controlled text directly in `run:`; pass via `env:` | 1 | zizmor |
| PIPE-04 | `pull_request_target` and `workflow_run` only with security review; never check out PR head in them | 1 | grep, review |
| PIPE-05 | No `secrets: inherit`; called workflows get named secrets only | 2 | grep |
| PIPE-06 | Allowed-actions policy at org: GitHub-owned, verified creators, and an explicit allow-list | 2 | org API |
| PIPE-07 | Reusable/required workflows from a central repo for build, scan, sign, deploy | 3 | org settings |

### Identity and secrets

*Numbers below are suggested defaults, tune to your environment.*

| ID | Rule | Level | Check |
|---|---|---|---|
| ID-01 | Cloud access via OIDC federation only; no static cloud keys in CI | 1 | secret inventory |
| ID-02 | OIDC trust conditions pin repo and environment (prod) or branch | 1 | IAM trust policy review |
| ID-03 | Production secrets stored as environment secrets behind a protected environment | 1 | environments API |
| ID-04 | Any remaining static secret has owner, expiry ≤ 90 days, rotation runbook | 2 | inventory |
| ID-05 | Secrets fetched at runtime from a secret manager by short-lived identity | 3 | review |

### Runners

| ID | Rule | Level | Check |
|---|---|---|---|
| RUN-01 | Public repos use hosted runners only | 1 | runner API |
| RUN-02 | Self-hosted runners ephemeral (one job per runner instance) | 2 | runner config |
| RUN-03 | Runner groups split by trust level; prod deploy runners only reachable from prod-deploy workflows | 2 | runner group config |
| RUN-04 | Runner egress restricted and logged | 3 | network policy |

### Build and artifact

| ID | Rule | Level | Check |
|---|---|---|---|
| ART-01 | Dependency and image scanning; Critical with fix available blocks merge/deploy | 1 | CI gate |
| ART-02 | Lock files committed; builds use them (`npm ci`, `pip install --require-hashes`, `go mod verify`) | 1 | review |
| ART-03 | Build once; promote the same digest to every environment | 2 | promotion record |
| ART-04 | SBOM generated and stored with every release | 2 | registry |
| ART-05 | Artifacts signed; signature verified at deploy or admission | 2 | cosign verify / admission policy |
| ART-06 | Build provenance (SLSA Build L3) generated and verified | 3 | attestation verify |

### Deploy

| ID | Rule | Level | Check |
|---|---|---|---|
| DEP-01 | Production deploy requires protected environment with reviewer ≠ author | 1 | environments API |
| DEP-02 | Deploys only from default branch or release tags | 1 | environment branch policy |
| DEP-03 | Rollback path tested per service | 2 | release checklist |
| DEP-04 | Deploy events sent to SIEM with commit SHA, actor, environment | 2 | SIEM query |

## 3. Levels summary

| Level | Meaning |
|---|---|
| 1 | Baseline. No pipeline ships to prod without it. |
| 2 | Required for Tier 1 / internet-facing / regulated services. |
| 3 | Target state for the golden pipeline. |

## 4. How to check

```bash
zizmor .github/workflows
scorecard --repo=github.com/<org>/<repo> --checks=Pinned-Dependencies,Token-Permissions,Branch-Protection,Dangerous-Workflow
gh api repos/<org>/<repo>/environments --jq '.environments[] | {name, rules: [.protection_rules[].type]}'
```

## 5. Review checklist for workflow PRs

- [ ] New `uses:` pinned to SHA, from an allowed source
- [ ] `permissions:` not widened without reason in PR description
- [ ] No new trigger on `pull_request_target`, `workflow_run`, `issue_comment` without security review
- [ ] No new secret referenced without owner and rotation
- [ ] No untrusted input in `run:`

## 6. Exceptions

| Repo | Rule ID | Reason | Compensating control | Risk owner (role) | Expires |
|---|---|---|---|---|---|

---

## Worked example (fictional)

Repo `<org>/checkout-service`, Tier 1, GitHub Actions, deploys to AWS via ECS.

Assessment at adoption:

| ID | Status | Fix |
|---|---|---|
| SRC-01 | pass | |
| SRC-03 | fail | enabled push protection |
| PIPE-01 | fail: no top-level permissions, deploy job had `write-all` | top-level `contents: read`; deploy job `id-token: write`, `contents: read` |
| PIPE-02 | fail: 7 of 9 actions on tags | pinned with Renovate `helpers:pinGitHubActionDigests` preset |
| PIPE-03 | fail: `run: echo "${{ github.event.pull_request.title }}"` in labeler job | moved to `env: TITLE: ...` and `echo "$TITLE"` |
| ID-01 | fail: `AWS_ACCESS_KEY_ID` secret | replaced with OIDC role `checkout-deploy-prod`, trust `sub` = `repo:<org>/checkout-service:environment:production`; key deactivated, then deleted after 7 days |
| ART-05 | fail | cosign keyless in build; ECS deploy step runs `cosign verify` with identity regexp for the release workflow |
| DEP-01 | pass | |

Result: Level 1 in 2 weeks, Level 2 in 7 weeks. Exception: RUN-02 (persistent self-hosted runner for a GPU test job) until <yyyy-mm-dd>, compensated by a dedicated runner group usable only by `checkout-service` non-deploy workflows.

## Done when

- [ ] Every Level 1 rule passes or has a dated exception
- [ ] Scanner checks run on every workflow PR
- [ ] Exceptions table reviewed monthly
- [ ] Standard version and date referenced in the repo README

Controls: NIST 800-53 CM-3, CM-5, AC-6, IA-5, SA-10, SA-11, SR-3, SR-4, SI-7. NIST SP 800-204D, NIST SP 800-218 (PO.3, PS.1, PS.2). SLSA v1.0 Build track. OpenSSF Scorecard checks.
