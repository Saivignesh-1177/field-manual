# Review notes: cloud-engineer, devops-engineer, site-reliability-engineer, kubernetes-platform-engineer

Reviewed 2026-12-07. Scope: roles/cloud-engineer, roles/devops-engineer, roles/site-reliability-engineer, roles/kubernetes-platform-engineer. No commits made.

## 1. Queue items

| # | Item | Location | Result | Source |
|---|---|---|---|---|
| 1 | `az keyvault certificate create -p "$(... show --query policy)"` | cloud-engineer/runbooks/certificate-expiry.md step 4 | **fixed**. `-p` takes JSON or `@file`. The policy is now exported to `policy.json` with read-only `id` and `attributes` stripped (`jq 'del(.id, .attributes)'`), then passed as `-p @policy.json`. The docs do not say whether the extra fields get rejected, but stripping them is safe either way. | https://learn.microsoft.com/en-us/cli/azure/keyvault/certificate?view=azure-cli-latest |
| 2 | `az pipelines runs list --result failed` | devops-engineer/cheatsheet.md | **verified**. `--result` accepts canceled, failed, none, partiallySucceeded, succeeded. `--top` is valid. | https://learn.microsoft.com/en-us/cli/azure/pipelines/runs?view=azure-cli-latest |
| 3 | `gh api orgs/<org>/audit-log?phrase=hashed_token:<hash>` | devops-engineer/runbooks/rotate-ci-secret.md step 6 | **fixed**. The phrase has to be `hashed_token:"<hash>"` with the hash in quotes. The hash is base64(SHA-256(token)) and must be URL-encoded (`+`, `/`, `=`). The URL is now single-quoted so the shell does not glob `?`. The hash command is included and the Enterprise Cloud note is kept. | https://docs.github.com/en/organizations/keeping-your-organization-secure/managing-security-settings-for-your-organization/identifying-audit-log-events-performed-by-an-access-token |
| 4 | `aws eks list-insights --filter categories=UPGRADE_READINESS` | kubernetes-platform-engineer/cheatsheet.md (and added to runbooks/cluster-upgrade.md as the preview step) | **verified**. Shorthand is `categories=...,kubernetesVersions=...,statuses=...`. Categories are UPGRADE_READINESS, MISCONFIGURATION and ROLLBACK_READINESS. | https://docs.aws.amazon.com/cli/latest/reference/eks/list-insights.html |
| 5a | `gcloud beta container backup-restore backups list` | kubernetes-platform-engineer/runbooks/etcd-backup-restore.md B1 | **verified, wording fixed**. The command exists only under `gcloud beta` and `gcloud alpha`; there is no GA path. `--location` and `--backup-plan` are optional (location can also come from the `gkebackup/location` property). The vague "confirm the exact CLI" hedge was replaced with that beta/alpha fact. | https://docs.cloud.google.com/sdk/gcloud/reference/beta/container/backup-restore/backups/list |
| 5b | `az dataprotection backup-instance list -g <rg> --vault-name <vault>` | same | **verified from knowledge** (dataprotection extension; `--resource-group` and `--vault-name` are required). Not fetched this session. | https://learn.microsoft.com/en-us/cli/azure/dataprotection/backup-instance?view=azure-cli-latest |
| 6 | K8s 1.33: Endpoints API deprecated; native sidecars GA | kubernetes-platform-engineer/templates/upgrade-plan.md worked example | **verified, no change**. Both are in v1.33: the stable Endpoints API is deprecated in favour of EndpointSlices, and SidecarContainers graduated to stable. Checked from the release notes as I know them; not fetched this session. | https://kubernetes.io/blog/2025/04/23/kubernetes-v1-33-release/ |
| 7 | `aws health describe-events --filter eventStatusCodes=open,services=<SERVICE>` | site-reliability-engineer/runbooks/dependency-outage.md, cheatsheet.md | **verified**. The docs' own example uses `--filter "services=EC2,eventStatusCodes=closed"`. Status values are open, closed, upcoming. The cheatsheet's support-plan note was corrected to "Business, Enterprise On-Ramp or Enterprise Support". | https://docs.aws.amazon.com/cli/latest/reference/health/describe-events.html |

## 2. Other issues fixed (17)

1. cloud-engineer/cheatsheet.md: the `az vm list-usage --query "[?currentValue>=limit*0.8]"` filter was invalid because JMESPath has no arithmetic. It now filters in jq.
2. cloud-engineer/cheatsheet.md: the NSG Resource Graph KQL now wraps the dynamic `sourceAddressPrefix` in `tostring()` before `in (...)`.
3. devops-engineer/cheatsheet.md: `gitleaks detect --source .` is deprecated, replaced with `gitleaks git --log-opts="--all" .` (8.19+), with the old form noted.
4. devops-engineer/runbooks/terraform-state-lock-and-drift.md: S3 `use_lockfile` version corrected to "1.10+, GA in 1.11".
5. devops-engineer/runbooks/rollback-bad-release.md: `kubectl argo rollouts undo` marked ⚠️.
6. Same file: ECS `update-service` rollback marked ⚠️, with a `describe-task-definition` preview added first.
7. Same file: App Service slot swap now shows `--action preview` first and marks the swap ⚠️ (`--action reset` cancels a preview).
8. kubernetes-platform-engineer/runbooks/cluster-upgrade.md: EKS, AKS and GKE control-plane upgrades marked ⚠️ one-way, with preview steps added (`aws eks list-insights`, `az aks get-upgrades`).
9. Same file: `kubectl get events --field-selector reason=FailedEviction` replaced. Drains blocked by a PDB get a 429 from the API and generate no such event. The new jq query lists PDBs with `disruptionsAllowed==0`.
10. kubernetes-platform-engineer/runbooks/etcd-backup-restore.md: `etcdutl snapshot status` added as an integrity check before `snapshot restore`.
11. kubernetes-platform-engineer/runbooks/node-notready.md: `kubectl delete node` marked ⚠️.
12. kubernetes-platform-engineer/cheatsheet.md: the Helm 4 rename of `--atomic` to `--rollback-on-failure` is noted.
13. site-reliability-engineer/runbooks/latency-spike.md: `kubectl delete pod` marked ⚠️.
14. site-reliability-engineer/cheatsheet.md: AWS Health API support-plan note corrected (same change as queue item 7).
15. "Suggested defaults, tune to your environment" label added above 18 threshold or target tables. Files: cloud README (3 tables), account-vending-request, tagging-and-cost-policy, devops README (4), cicd-pipeline-security-standard, iac-module-standard, secrets-management-standard, SRE README (2), slo-sli-definition (budget policy), k8s README (2), upgrade-plan (rings).
16. Inline suggested-default labels added in dr-failover-test (test cadence), disk-full (trigger thresholds) and rotate-ci-secret (7-day delete).
17. Error budget table arithmetic in the SRE cheatsheet checked: all 15 cells, the 14.4 burn rate maths and the multi-window pairs are correct. No change.

Checked with no issues found:
- Style: no em or en dashes, none of the banned words, no emails (so no placeholder emails needed changing), no personal names or employers.
- Links: there are no markdown links in these folders. All backtick file references (`templates/...`, `runbooks/...`, `../../devops-engineer/runbooks/rollback-bad-release.md`) resolve.

Fully reviewed:
- All 4 cheatsheets.
- cloud runbooks: certificate-expiry, dr-failover-test, quota-limit-hit. Commands only in vm-instance-unreachable.
- devops runbooks: terraform-state-lock-and-drift, rollback-bad-release, rotate-ci-secret. Commands only in broken-pipeline-after-action-update.
- SRE runbooks: disk-full, dependency-outage, high-error-rate. Destructive commands only in latency-spike.
- k8s runbooks: etcd-backup-restore, cluster-upgrade, compromised-pod, node-notready. Commands only in admission-policy-blocking-deploys.
- Templates and READMEs: inline commands only.

## 3. Uncertain or for a second look

- Item 1: whether `az keyvault certificate create` actually rejects the read-only `id` and `attributes` fields is not documented. The fix avoids the question rather than settling it.
- Items 5b and 6: verified from knowledge, not fetched this session.
- Helm 4 `--atomic` rename: from memory of the Helm 4 release notes, not fetched.
- Terraform `use_lockfile` (experimental in 1.10, GA in 1.11): from memory, not fetched.
- cloud-engineer/cheatsheet.md: CIS AWS control numbers (1.4, 1.5, 5.2, 5.6) match CIS AWS Foundations v3.0. Newer benchmark versions may renumber them; whoever owns control mapping should confirm the target benchmark version.
- quota-limit-hit.md mentions `gcloud beta quotas preferences create`. It is already hedged in the text and may be GA now. Not checked.
- aws acm list-certificates (cloud cheatsheet and certificate-expiry): by default it may not return every key type unless `--includes keyTypes=...` is set. Left unchanged, but worth a note if the reviewer agrees.
