# Runbook: Terraform state lock and drift recovery

Purpose: clear a stuck state lock safely, and bring state, code and real infrastructure back into agreement after drift.

Use when: `Error acquiring the state lock`, or a plan shows changes nobody made in code, or `terraform plan -refresh-only -detailed-exitcode` exits 2 in the nightly drift job.

## Preconditions

- Access to the state backend (S3, Azure Blob, GCS, HCP Terraform) with the pipeline role or break-glass.
- Nobody else applying to this stack right now (announce in the team channel).

---

## Part A: stuck lock

### A1. Read the lock

The error prints `ID`, `Who`, `Operation`, `Created`. Find that run.

| Backend | Where the lock lives | Inspect |
|---|---|---|
| S3 with `use_lockfile = true` (Terraform 1.10+, GA in 1.11) | `<key>.tflock` object next to the state | `aws s3api head-object --bucket <bucket> --key <key>.tflock` |
| S3 with DynamoDB (legacy, deprecated) | item `LockID = <bucket>/<key>` | `aws dynamodb get-item --table-name <table> --key '{"LockID":{"S":"<bucket>/<key>"}}'` |
| azurerm | blob lease on the state blob | `az storage blob show --account-name <sa> --container-name <c> --name <key> --auth-mode login --query properties.lease` |
| gcs | `<prefix>/<workspace>.tflock` object | `gcloud storage ls gs://<bucket>/<prefix>/` |
| HCP Terraform / Enterprise | workspace lock | workspace UI or API |

### A2. Is the holder alive?

- CI run still in progress: wait or cancel that run (`gh run cancel <run-id>`). Cancelled runs often leave the lock; go to A3.
- Run died (runner lost, timeout, laptop closed): go to A3.
- Unknown holder: ask in channel; check CI history for the timestamp in `Created`.

### A3. Release

```bash
terraform force-unlock <lock-id>                # ⚠️ only after A2 confirms no live run
```

Fallbacks if force-unlock fails:
- azurerm: ⚠️ `az storage blob lease break --account-name <sa> --container-name <c> --blob-name <key> --auth-mode login`
- DynamoDB: ⚠️ delete the lock item (`aws dynamodb delete-item` with the same key)
- S3 lockfile / gcs: ⚠️ delete the `.tflock` object

### A4. Check state integrity after a crashed apply

A crash mid-apply can leave resources created but not recorded.

```bash
terraform state pull > state-after-crash.tfstate
terraform plan -out=tfplan
```

If plan wants to create something that already exists, import it (Part B, B3) rather than letting it fail or create a duplicate.

---

## Part B: drift

### B1. Measure

```bash
terraform plan -refresh-only -detailed-exitcode -out=refresh.tfplan
terraform show refresh.tfplan
```

### B2. Find who/what changed it (security step)

Drift in IAM, network rules, encryption or logging settings is a security event until explained.

```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=<resource-id> --max-results 20 --query 'Events[].[EventTime,EventName,Username]' --output table
az monitor activity-log list --resource-id <resource-id> --offset 7d --query "[].{t:eventTimestamp,who:caller,op:operationName.value}" -o table
gcloud logging read 'protoPayload.resourceName:"<resource-name>"' --freshness=7d --limit=20
```

If the actor is unknown, the change weakens security, or it came from a non-pipeline identity in prod: stop, raise with Security, keep the evidence.

### B3. Decide per resource

| Case | Action | Command |
|---|---|---|
| Manual change was wrong | Revert: apply code | `terraform apply` with the normal plan |
| Manual change was right (hotfix) | Codify: update code to match, then plan shows no change | PR |
| Attribute managed by something else (autoscaler, policy, tags added by platform) | Ignore that attribute | `lifecycle { ignore_changes = [<attr>] }` |
| Resource created outside Terraform that should be managed | Import | `import { to = <address> id = "<id>" }` block, then `terraform plan` |
| Resource deleted outside Terraform | Recreate via apply, or remove from code | apply / delete from code |
| Resource should no longer be managed | Forget | `removed { from = <address> lifecycle { destroy = false } }` block (TF ≥ 1.7), or ⚠️ `terraform state rm -dry-run <address>` then without `-dry-run` |

Accepting real-world values into state without changing code (`terraform apply -refresh-only`) only updates state; the next normal plan will still try to revert. Use it only as a step towards codifying.

### B4. Prevent

- Nightly drift job on every prod stack, alert on exit code 2.
- Read-only console roles in prod; write via pipeline role only.
- Alert on writes to prod by identities other than the pipeline (CloudTrail/Activity Log/Audit Log query in SIEM).

## Verification

- [ ] `terraform plan` shows no changes (or only intended ones)
- [ ] Lock released and the next pipeline run succeeds
- [ ] Every drifted security-relevant attribute explained

## Rollback

Before any state surgery: `terraform state pull > backup-<timestamp>.tfstate`. Remote backends with versioning (S3 versioning, blob versioning, GCS object versioning) also keep earlier state versions. ⚠️ To restore, `terraform state push backup.tfstate` (refuses if lineage/serial conflict; `-force` overrides, use only with a second reviewer).

## Evidence to keep

- Lock info and the run that held it
- Drift report, audit log extract, decision per resource
- State backup file location (protect it: it may contain sensitive values)

Controls: NIST 800-53 CM-3, CM-6, CM-8(3) (unauthorised component detection), AU-6, SI-4.
