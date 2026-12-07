# DevOps Engineer: handbook

Purpose: what a DevOps engineer owns (the path from commit to production), how it is measured, and the security duties that come with owning the software supply chain.

Use when: you are new to the role, defining a platform team charter, or deciding who fixes a broken pipeline, a leaked CI secret or a drifted Terraform stack.

---

## 1. What the role owns

The DevOps engineer owns the delivery system: source control settings, CI/CD pipelines and runners, artifact registries, infrastructure-as-code modules and state, environment promotion, and the secrets that pipelines use. The pipeline is a production system with admin rights to every environment it deploys to. Attackers know this (SolarWinds, Codecov, the 2025 `tj-actions/changed-files` compromise). Treat the pipeline as the most privileged identity in the company.

| Owns outright | Shares | Does not own (must not break) |
|---|---|---|
| CI/CD platform config, runners, reusable workflows | IaC for landing zone (with Cloud Eng) | Application business logic |
| Branch protection / rulesets, CODEOWNERS policy | Release decisions (with app teams) | Production on-call for app SLOs (SRE/app) |
| Artifact registries, signing, SBOM generation | Secrets platform (with Security/Cloud) | Detection rules (SOC) |
| IaC module library, state backends | Cluster deploy tooling (with K8s platform) | Data access decisions |
| Environment promotion rules | Incident response for pipeline compromise (with Security) | |
| Pipeline secrets and OIDC trust | | |

---

## 2. Zone-by-zone responsibilities

### Identity

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Pipeline to cloud auth | OIDC federation (GitHub Actions, GitLab, Azure DevOps workload identity) with subject claims pinned to repo + branch/environment | Separate role per environment; prod role trust requires protected environment claim | IA-5, AC-6 |
| Human access to SCM | SSO enforced, MFA required for org members, outside collaborators reviewed | Org owners ≤ 3, admin via just-in-time team membership | AC-2, IA-2 |
| Bot and app tokens | GitHub Apps / fine-grained PATs with expiry, scoped to repos | No classic PATs; token inventory with owner and expiry | IA-5(1) |
| `GITHUB_TOKEN` / job token | `permissions:` set to read-only by default at org level | Each job declares only what it needs | AC-6 |

### Network

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Runners | Hosted runners for untrusted code; self-hosted only for private repos | Ephemeral self-hosted runners (one job, then destroyed) in an isolated network segment | SC-7, CM-7 |
| Runner egress | Known egress IPs for allow-lists | Egress restricted to registries, SCM, cloud APIs; outbound monitored (e.g. harden-runner) | SC-7(5) |
| Deploy targets | Pipelines reach private endpoints via private runners or deploy agents | No public management endpoints required for deploys | SC-7 |

### Data

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Secrets in repos | Push protection / secret scanning on all repos | Pre-commit hooks plus server-side push protection; history scanned at onboarding | IA-5(7), SA-11 |
| Terraform state | Remote backend, encrypted, versioned, access restricted to pipeline role and break-glass | State never contains plaintext secrets that matter (use references, ephemeral resources); state access logged | SC-28, AC-3 |
| Build logs | Secrets masked | Logs retained per policy and not world-readable | AU-9 |

### Workload

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Base images | Approved base images, rebuilt on CVE | Distroless/minimal, digest-pinned, rebuilt weekly | CM-2, SI-2 |
| Vulnerability gates | Image and dependency scanning in CI, criticals block | Exceptions with expiry; reachability-aware triage | RA-5, SI-2 |
| Runtime config | Config from environment, not baked in | Same artifact promoted across environments, only config differs | CM-2 |

### Detection & Response

*Numbers below are suggested defaults, tune to your environment.*

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| SCM audit log | Org audit log streamed to SIEM | Alerts on: branch protection change, new deploy key, new org owner, workflow file change in protected repo, self-hosted runner registered | AU-2, AU-6 |
| Pipeline compromise playbook | Documented: rotate secrets, revoke tokens, audit runs | Rehearsed annually; can list every secret a workflow could read in < 30 min | IR-4, IR-8 |
| Deploy audit trail | Who deployed what, when, from which commit | Deploy events in SIEM correlated with cloud audit logs | AU-3, AU-12 |

### Governance

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Change control | PR review required, CI must pass | Required reviews from CODEOWNERS, signed commits for protected branches, change records generated from PRs | CM-3, CM-5 |
| Separation of duties | Author cannot approve own PR | Prod deploy needs environment approval by someone other than the author | AC-5 |
| Evidence | Deploy history exportable | Automated evidence (PR, approvals, scan results, SBOM, provenance) per release | CA-7, AU-6 |

### Delivery (CI/CD, IaC, supply chain)

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Third-party actions/plugins | Pinned to full commit SHA, allow-list at org | Dependabot/Renovate updates SHAs with review; fork of critical actions | SR-3, SR-5, SR-11 |
| Build integrity | Builds run from CI only, not laptops | SLSA Build L3: isolated, provenance generated and verified at deploy | SR-4, SI-7 |
| Signing | Images signed (cosign/Notation) | Admission or deploy step verifies signature and provenance | SI-7, CM-14 |
| SBOM | SBOM per release (SPDX or CycloneDX) | SBOM stored with artifact, queried during CVE response | CM-8, SR-4 |
| IaC policy | `terraform validate`, lint, static checks in PR | Policy-as-code (OPA/Conftest, Checkov, Sentinel) blocking on high risk | CM-6, SA-11 |

### AI Systems

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| AI coding assistants and agents in CI | Run with read-only token unless a human approves write | Agent jobs on isolated runners, no access to deploy secrets; prompt-injection from issue/PR text treated as untrusted input | AC-6, SI-10 |
| Model artifacts | Stored in registry with hash, scanned like any binary | Model provenance and signing, same promotion rules as code | SR-4, SI-7 |

---

## 3. Cadence calendar

*Numbers below are suggested defaults, tune to your environment.*

| When | What | Output |
|---|---|---|
| Daily | Pipeline failure rate dashboard; failed scheduled jobs; Dependabot/Renovate PR queue | Fix or assign each red pipeline on main |
| Daily | Review alerts from SCM audit stream | Closed or escalated |
| Weekly | Merge action/plugin SHA updates after reading changelogs; drift report for IaC stacks | Updated pins; drift tickets |
| Weekly | Runner fleet health (queue time, failed provisioning) | Capacity tweak |
| Monthly | Token and secret inventory: expiring in 30 days, unused in 90 | Rotation tickets, deletions |
| Monthly | DORA metrics report per team | Trends and one improvement item |
| Quarterly | Org settings review (default permissions, allowed actions, rulesets, outside collaborators) | Settings diff, fixes |
| Quarterly | Restore test for Terraform state and artifact registry | Evidence |
| Annual | Pipeline compromise tabletop; SLSA level review | Tabletop report, roadmap |

---

## 4. First 30 / 60 / 90 days

**Days 1 to 30**
- Inventory: SCM orgs, CI systems, runners (hosted vs self-hosted), registries, state backends, every secret store used by pipelines.
- Check: org default `GITHUB_TOKEN` permissions, allowed actions policy, branch protection/rulesets on default branches of production repos.
- Grep all workflows for `pull_request_target`, `workflow_run`, unpinned `uses:` tags, `secrets: inherit`, long-lived cloud keys.
- Measure baseline DORA metrics for 3 key services.

**Days 31 to 60**
- Move the top 10 deploy pipelines to OIDC; delete the static cloud keys they used.
- Pin third-party actions to SHAs org-wide; enable Dependabot for the `github-actions` ecosystem.
- Publish the CI/CD pipeline security standard (`templates/cicd-pipeline-security-standard.md`).
- Turn on secret scanning push protection everywhere.

**Days 61 to 90**
- Image signing and SBOM in the golden pipeline; verification at deploy for one production service.
- IaC module standard published; first 5 modules conformant.
- Environment promotion record in use for every production release.
- Rehearse "rotate a CI secret" and "rollback a bad release" runbooks with an app team.

---

## 5. How the role is measured

DORA definitions follow the DORA research program (dora.dev). Measure per service, report as distributions, not single averages.

*Numbers below are suggested defaults, tune to your environment.*

| Metric | Formula | Target range (high performers) | Notes |
|---|---|---|---|
| Deployment frequency | production deploys / day (per service) | on demand, multiple per day | Count successful prod deploys |
| Lead time for changes | median(deploy_time − commit_time) for commits reaching prod | < 1 day | Use commit time of first commit in the change |
| Change failure rate | deploys causing incident, rollback or hotfix / total deploys | 0 to 15% | Define "failure" once and keep it |
| Failed deployment recovery time | median(restored_time − failed_deploy_time) | < 1 hour | DORA renamed this from MTTR in 2023 |
| Pipeline success rate (main) | successful runs on default branch / runs | ≥ 90% | Flaky tests count as failures |
| Mean pipeline duration | median(pipeline end − start) for default branch | < 15 min for CI, < 30 min to prod | p90 matters too |
| Third-party actions pinned to SHA | SHA-pinned `uses:` / all third-party `uses:` | 100% | Exclude local and same-org actions if you choose, but say so |
| Long-lived cloud credentials in CI | count of static cloud keys in CI secret stores | 0 | |
| Signed and attested releases | prod artifacts with verified signature + provenance / prod artifacts | 100% for Tier 1 | |
| Secret rotation SLA | secrets rotated within policy period / secrets in scope | ≥ 95% | |

---

## 6. RACI with neighbouring roles

| Activity | DevOps | Cloud Eng | SRE | K8s Platform | AppSec / Security Eng | App team |
|---|---|---|---|---|---|---|
| CI/CD platform and runners | A/R | C | I | C | C | I |
| Pipeline security standard | R | C | I | C | A | I |
| Reusable workflows / golden pipeline | A/R | I | C | C | C | C |
| Application pipeline config | C | I | I | I | C | A/R |
| IaC module library | A/R | R | I | C | C | I |
| Landing zone IaC | C | A/R | I | C | C | I |
| Secrets platform (Vault/Key Vault/Secrets Manager) | R | R | I | C | A | I |
| CI secret rotation | A/R | C | I | I | C | R |
| Release / rollback decision | C | I | C | I | I | A/R |
| Image signing and admission verification | R | I | I | A/R (admission) | C | I |
| Pipeline compromise response | R | C | I | C | A | C |
| DORA metrics reporting | A/R | I | C | I | I | C |

---

## 7. Failure modes

*Numbers below are suggested defaults, tune to your environment.*

| Failure mode | Early signal | Fix |
|---|---|---|
| Pipeline as a skeleton key | One CI identity with Owner/Admin across all environments | Per-environment OIDC roles, prod behind environment protection |
| Mutable third-party actions | `uses: org/action@v3` everywhere | SHA pins + allow-list + update bot |
| `pull_request_target` with checkout of PR head | Forked PR can run code with secrets | Split into unprivileged build + privileged comment workflow; never check out untrusted code in privileged context |
| Self-hosted runners on public repos | Persistent runners shared between repos | Ephemeral runners, private repos only, runner groups per trust level |
| Secrets in Terraform state | `terraform state pull` shows passwords | Generate secrets in the secret store, pass references; restrict state read |
| Rebuild per environment | Different image digest in prod vs test | Build once, promote by digest |
| Console hotfix never back-ported | Drift report shows manual change | Drift alert, 24h rule to codify or revert |
| Flaky pipeline normalised | "Just re-run it" culture, success rate < 80% | Quarantine flaky tests, track flake rate |

---

## 8. What good looks like

| Level | Scope | Security signal | Ready for next level when |
|---|---|---|---|
| Junior | Fixes pipeline failures, writes workflows from templates, updates pins | Never pastes a secret into a workflow file; asks why a job needs `write` | Can explain each permission their workflows request |
| Mid | Owns the golden pipeline or IaC module library; designs promotion flow | Designs OIDC trust conditions; reviews workflows for injection | Moves a team from static keys to OIDC end to end |
| Senior | Sets delivery standards across the org; owns supply-chain posture | Can produce SLSA provenance story and pipeline threat model; leads compromise tabletop | Other teams adopt the standard voluntarily because it is the easiest path |

Interview signals:
- Explains why `pull_request_target` is dangerous and how to use it safely.
- Knows what the `sub` claim in a GitHub OIDC token contains and how to restrict a cloud role on it.
- Can describe recovering from a Terraform state lock and from state drift without `-lock=false` as a first move.
- Talks about change failure rate as a team signal, not a blame metric.

---

## 9. Files in this folder

- `cheatsheet.md`
- `templates/cicd-pipeline-security-standard.md`
- `templates/release-checklist.md`
- `templates/iac-module-standard.md`
- `templates/environment-promotion-record.md`
- `templates/secrets-management-standard.md`
- `runbooks/broken-pipeline-after-action-update.md`
- `runbooks/terraform-state-lock-and-drift.md`
- `runbooks/rollback-bad-release.md`
- `runbooks/rotate-ci-secret.md`

References: [DORA metrics](https://dora.dev/guides/dora-metrics-four-keys/), [SLSA](https://slsa.dev/), [NIST SP 800-218 SSDF](https://csrc.nist.gov/pubs/sp/800/218/final), [NIST SP 800-204D](https://csrc.nist.gov/pubs/sp/800/204/d/final) (CI/CD supply chain), [GitHub Actions security hardening](https://docs.github.com/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions), [OpenSSF Scorecard](https://securityscorecards.dev/).
