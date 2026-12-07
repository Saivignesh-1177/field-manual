# DevOps Engineer: cheatsheet

Purpose: the gh, git, terraform, cosign, scanner and bash lines used most when running and securing delivery pipelines.

Use when: a pipeline is red, a release needs checking, state is stuck, or you are auditing workflows. Replace `<placeholders>`. Read-only unless marked ⚠️.

---

## 1. Pipeline triage (GitHub Actions)

```bash
gh run list --branch main --limit 10                                  # recent runs on main, find the first red one
gh run list --workflow <workflow-file>.yml --status failure --limit 5 # failures of one workflow
gh run view <run-id> --log-failed                                     # only the failing step logs
gh run view <run-id> --json jobs --jq '.jobs[] | select(.conclusion=="failure") | .name'   # which jobs failed
gh run rerun <run-id> --failed                                        # rerun failed jobs only (after a fix or for a known flake)
gh run watch <run-id>                                                 # follow a run live
gh workflow run <workflow-file>.yml --ref main -f environment=staging # manual dispatch with inputs
gh workflow disable <workflow-file>.yml                               # ⚠️ stop a workflow from running (e.g. compromised action), re-enable with gh workflow enable
```

```bash
# Azure DevOps (azure-devops extension)
az pipelines runs list --top 10 --result failed --query "[].{id:id,pipeline:definition.name,branch:sourceBranch}" -o table
```

## 2. Workflow security audit (run in repo root)

```bash
# third-party actions not pinned to a 40-char SHA
grep -rnE 'uses:\s*[^./][^@]+@' .github/workflows | grep -vE '@[0-9a-f]{40}'
# privileged triggers that need a manual review
grep -rnE 'pull_request_target|workflow_run' .github/workflows
# untrusted event text interpolated straight into run: (script injection)
grep -rnE '\$\{\{\s*github\.event\.(issue|pull_request|comment|review|head_commit)\.[a-z_.]*(title|body|message|ref|label)' .github/workflows
# jobs that pass every secret to a called workflow
grep -rn 'secrets: inherit' .github/workflows
# workflows with no top-level permissions block
for f in .github/workflows/*.y*ml; do grep -q '^permissions:' "$f" || echo "no top-level permissions: $f"; done
actionlint                                                            # syntax and expression checks
zizmor .github/workflows                                              # security-focused static analysis for Actions
```

## 3. Repo and org settings (gh api)

```bash
gh api repos/<owner>/<repo>/actions/permissions/workflow             # default GITHUB_TOKEN permission (want "read")
gh api orgs/<org>/actions/permissions                                # allowed actions policy at org level
gh api repos/<owner>/<repo>/rulesets --jq '.[] | {id,name,enforcement}'
gh api repos/<owner>/<repo>/branches/main/protection                 # classic branch protection (404 if rulesets only)
gh api repos/<owner>/<repo>/environments --jq '.environments[] | {name, rules: [.protection_rules[].type]}'
gh api repos/<owner>/<repo>/actions/runners --jq '.runners[] | {name,status,labels:[.labels[].name]}'
gh api repos/<owner>/<repo>/keys --jq '.[] | {id,title,read_only,created_at}'   # deploy keys (write keys are high risk)
```

## 4. Secrets and OIDC trust

```bash
gh secret list                                   # repo secrets (names and updated date only)
gh secret list --env production                  # environment secrets
gh secret list --org <org>                       # org secrets
gh secret set <NAME> --env production < value.txt   # set from file, never from shell history
gh variable list                                 # non-secret config
# AWS: OIDC providers and the trust policy of a CI role (check the sub condition)
aws iam list-open-id-connect-providers
aws iam get-role --role-name <ci-role> --query 'Role.AssumeRolePolicyDocument.Statement[].Condition'
# Azure: federated credentials on an app registration (subject should name repo + environment/branch)
az ad app federated-credential list --id <app-id> --query "[].{name:name,subject:subject,issuer:issuer}" -o table
# GCP: workload identity provider attribute condition
gcloud iam workload-identity-pools providers describe <provider> --workload-identity-pool=<pool> --location=global --format="value(attributeCondition)"
```

Expected GitHub OIDC `sub` forms: `repo:<org>/<repo>:environment:<env>`, `repo:<org>/<repo>:ref:refs/heads/main`, `repo:<org>/<repo>:pull_request`. A trust condition that uses `repo:<org>/*` lets any repo in the org assume the role.

## 5. Git (releases and recovery)

```bash
git log --oneline <prev-tag>..<new-tag>                 # what is in this release
git log --format='%h %G? %an %s' -20                    # signature status per commit (G good, N none)
git revert --no-edit <sha>                              # undo one commit with a new commit
git revert -m 1 <merge-sha>                             # undo a merge commit, keep mainline parent
git bisect start <bad> <good>                           # find the commit that broke it
git tag -s v<x.y.z> -m "release v<x.y.z>"               # signed tag (GPG or SSH signing configured)
gh release create v<x.y.z> --generate-notes --verify-tag
```

## 6. Terraform

```bash
terraform fmt -check -recursive
terraform validate
terraform plan -out=tfplan -lock-timeout=5m              # wait for lock instead of failing at once
terraform show -json tfplan | jq -r '.resource_changes[] | select(.change.actions != ["no-op"]) | "\(.change.actions|join(",")) \(.address)"'
terraform plan -refresh-only -detailed-exitcode          # drift: exit 0 none, 2 drift, 1 error
terraform state pull > state-backup-$(date +%Y%m%d%H%M).tfstate   # backup before any state surgery
terraform state rm -dry-run <address>                    # preview
terraform state rm <address>                             # ⚠️ forget a resource (does not delete it)
terraform state mv -dry-run <old> <new>                  # preview; prefer moved {} blocks in code
terraform force-unlock <lock-id>                         # ⚠️ only when you are sure no run holds the lock
terraform providers lock -platform=linux_amd64 -platform=darwin_arm64 -platform=windows_amd64   # lock file covers all dev/CI platforms
```

## 7. Artifacts: scan, SBOM, sign, verify

```bash
trivy image --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed <registry>/<image>:<tag>
trivy config --severity HIGH,CRITICAL .                  # IaC misconfig scan
syft <registry>/<image>@sha256:<digest> -o spdx-json > sbom.spdx.json
grype sbom:sbom.spdx.json --fail-on high
crane digest <registry>/<image>:<tag>                    # resolve tag to digest before signing/promoting
cosign sign --yes <registry>/<image>@sha256:<digest>     # keyless (OIDC) sign in CI
cosign verify <registry>/<image>@sha256:<digest> \
  --certificate-identity-regexp '^https://github.com/<org>/<repo>/\.github/workflows/' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
gh attestation verify oci://<registry>/<image>@sha256:<digest> --owner <org>   # GitHub artifact attestations
```

## 8. Secret leak quick checks

```bash
gitleaks git --log-opts="--all" .                        # whole history (gitleaks 8.19+; older: gitleaks detect --source .)
trufflehog git file://. --only-verified                  # only secrets that still work
gh api repos/<owner>/<repo>/secret-scanning/alerts --jq '.[] | select(.state=="open") | {number,secret_type,created_at}'
```

## 9. PowerShell equivalents (Windows runners)

```powershell
$ErrorActionPreference = 'Stop'                          # fail the step on first error
Get-FileHash .\artifact.zip -Algorithm SHA256            # record artifact hash in the release record
gh run view <run-id> --log-failed | Select-String -Pattern 'error' -Context 2,2
```

## 10. Decisions

| Situation | Do | Do not |
|---|---|---|
| Action update broke the build | Pin back to last good SHA, open an issue | Switch to `@main` "for now" |
| Need cloud creds in CI | OIDC role with `sub` pinned to repo + environment | Store an access key as a secret |
| Hotfix to prod | Same pipeline, expedited review | Deploy from a laptop |
| Lock stuck on state | Find the holder, wait or cancel that run | `-lock=false` |
| Secret printed in a log | Rotate first, then delete logs | Only delete the log |
| Fork PR needs secrets for a test | Run tests without secrets; post results with a separate privileged workflow | `pull_request_target` + checkout of PR head |
