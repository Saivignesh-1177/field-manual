# Runbook: roll back a bad release

Purpose: return a service to its last good version fast, through the pipeline, without losing the audit trail or breaking data.

Use when: a release raises error rate, latency or burn rate beyond the rollback trigger in the release checklist, or introduces a security regression (auth bypass, data exposure).

## Trigger

- SLO burn rate alert or canary analysis fails after a deploy, or
- Release owner / incident commander calls rollback, or
- Security reports the new version exposes data or bypasses auth (roll back first, investigate after).

## Preconditions

- Previous good version and its digest known (release checklist / promotion record).
- Database migrations in the bad release are backward compatible (expand/contract). If not, see step 4 before rolling back.
- Incident channel open; one person drives, one person scribes.

## Decision: roll back, roll forward, or flag off?

| Situation | Choose |
|---|---|
| Problem is behind a feature flag | Flag off (fastest, no deploy) |
| Bad version, previous is compatible with current data | Roll back |
| Migration already changed data in a way the old version cannot read | Roll forward with a fix (or restore data, which is slower) |
| Security exposure, any version | Stop exposure first: flag off, block route at WAF/ingress, or scale to zero; then roll back |

## Steps

### 1. Freeze

Pause further deploys to the service (disable auto-deploy or lock the environment). Tell the channel: "Rolling back <service> to <version>, freeze in effect."

### 2. Roll back through the pipeline

Redeploy the previous digest. Use the same pipeline so approvals, logs and deploy events stay consistent.

```bash
# GitHub Actions: re-run the deploy workflow for the previous release tag
gh workflow run deploy.yml --ref v<previous> -f environment=production
gh run watch $(gh run list --workflow deploy.yml --limit 1 --json databaseId --jq '.[0].databaseId')
```

Platform-native fallbacks when the pipeline itself is broken (record what you did, reconcile Git after):

```bash
# Kubernetes Deployment
kubectl rollout history deployment/<name> -n <ns>
kubectl rollout undo deployment/<name> -n <ns> --to-revision=<rev>        # ⚠️ changes live state outside GitOps
kubectl rollout status deployment/<name> -n <ns> --timeout=5m
# Helm release
helm history <release> -n <ns>
helm rollback <release> <revision> -n <ns> --dry-run                      # preview
helm rollback <release> <revision> -n <ns> --wait                         # ⚠️
# Argo Rollouts
kubectl argo rollouts abort <rollout> -n <ns>
kubectl argo rollouts undo <rollout> -n <ns>                              # ⚠️
# AWS ECS: point service back at previous task definition revision
aws ecs describe-task-definition --task-definition <family>:<previous-rev> --query 'taskDefinition.containerDefinitions[].image'   # preview: confirm the image
aws ecs update-service --cluster <cluster> --service <svc> --task-definition <family>:<previous-rev>   # ⚠️
# Azure App Service with slots: swap back
az webapp deployment slot swap -g <rg> -n <app> --slot staging --target-slot production --action preview   # preview: applies target settings to source slot
az webapp deployment slot swap -g <rg> -n <app> --slot staging --target-slot production                    # ⚠️ complete the swap (--action reset cancels a preview)
```

With GitOps (Argo CD / Flux): revert the commit that bumped the image in the config repo. A manual `kubectl` change will be overwritten by the next sync; if you must, suspend sync first (`flux suspend kustomization <name>` or disable auto-sync on the Argo CD app) and record it.

### 3. Verify

- Running digest equals the previous good digest:

```bash
kubectl get deploy <name> -n <ns> -o jsonpath='{.spec.template.spec.containers[*].image}'
aws ecs describe-services --cluster <cluster> --services <svc> --query 'services[0].taskDefinition'
```

- Error rate and latency back to baseline for 15 minutes; burn rate alert resolves.

### 4. Data considerations

- If the bad version wrote data the old version cannot handle, decide with the data owner: repair script, restore point-in-time to a side copy and merge, or roll forward.
- Do not run down-migrations that drop columns with data unless tested and approved.

### 5. Revert in source

- Revert the bad change on main (`git revert <sha>` or `git revert -m 1 <merge-sha>`), so the next deploy does not reship it.
- Unfreeze when main is safe.

## Verification checklist

- [ ] Previous digest running everywhere (all regions/clusters)
- [ ] SLIs at baseline 15 min
- [ ] GitOps/config repo matches live state
- [ ] Bad change reverted or behind a flag on main
- [ ] Freeze lifted with announcement

## Rollback of the rollback

If the previous version also fails (e.g. dependency changed): escalate to incident commander; candidates are the version before that, or a hotfix. Do not loop through versions blindly.

## Evidence to keep

- Timeline: deploy time, detection, decision, rollback complete
- Digests (bad and restored), pipeline run URLs
- Any manual commands run outside the pipeline
- Change failure recorded for DORA metrics; postmortem link if SEV2+

Controls: NIST 800-53 CM-3, CP-10, IR-4, SI-7. DORA change failure rate and failed deployment recovery time are fed by this record.
