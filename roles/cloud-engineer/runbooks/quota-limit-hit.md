# Runbook: quota or service limit hit

Purpose: unblock a deployment or scale-out that failed on a cloud quota, and stop it happening again.

Use when: errors like `QuotaExceeded`, `OperationNotAllowed ... exceeding approved ... quota` (Azure), `VcpuLimitExceeded`, `LimitExceededException`, `InsufficientInstanceCapacity` (AWS), `QUOTA_EXCEEDED`, `ZONE_RESOURCE_POOL_EXHAUSTED` (GCP).

## Trigger

A pipeline, autoscaler or operator action fails with a quota/limit/capacity error.

## Preconditions

- Rights to view and request quota changes in the affected account/subscription/project.
- The exact error text, region, and resource type.

## Step 0: quota or capacity?

| Error | Type | Fix path |
|---|---|---|
| Quota / limit exceeded | Your allocation | Request increase (minutes to days) |
| AWS `InsufficientInstanceCapacity`, GCP `ZONE_RESOURCE_POOL_EXHAUSTED`, Azure `AllocationFailed` / `ZonalAllocationFailed` | Provider has no capacity | Change size, zone or region; quota increase will not help |
| API throttling (`Throttling`, `429`, `RequestLimitExceeded`) | Rate limit | Back off, batch calls, check for a runaway loop |

A sudden spike in quota usage you did not plan is a security signal: cryptomining on stolen credentials shows up first as a vCPU or GPU quota error. Check who launched what before raising the limit.

```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=RunInstances --max-results 50 --query 'Events[].[EventTime,Username]' --output table
az monitor activity-log list --offset 6h --query "[?operationName.value=='Microsoft.Compute/virtualMachines/write'].{t:eventTimestamp,who:caller}" -o table
gcloud logging read 'protoPayload.methodName:"compute.instances.insert"' --freshness=6h --limit=50 --format="table(timestamp,protoPayload.authenticationInfo.principalEmail)"
```

## Steps

### 1. See current usage vs limit

```bash
az vm list-usage --location <region> -o table
az network list-usages --location <region> -o table
aws service-quotas list-service-quotas --service-code ec2 --query 'Quotas[].[QuotaName,QuotaCode,Value]' --output table
gcloud compute regions describe <region> --flatten=quotas --format="table(quotas.metric,quotas.usage,quotas.limit)"
gcloud compute project-info describe --flatten=quotas --format="table(quotas.metric,quotas.usage,quotas.limit)"   # global quotas
```

### 2. Immediate relief (pick what fits)

- Delete what you do not need: failed deployments, orphaned disks, stopped instances in sandboxes (⚠️ confirm owner).
- Use a size family with free quota (Azure quotas are per VM family; AWS On-Demand vCPU quotas are per instance-class group).
- Deploy in another approved region that already has headroom (only if data residency and DR plans allow).

### 3. Request the increase

```bash
# AWS
aws service-quotas request-service-quota-increase --service-code ec2 --quota-code <quota-code> --desired-value <n>
aws service-quotas list-requested-service-quota-change-history --service-code ec2 --query 'RequestedQuotas[].[QuotaName,DesiredValue,Status]' --output table
```

- Azure: compute vCPU quotas can be requested in the portal (Quotas blade) or through the `az quota` extension; larger requests become support tickets.
- GCP: Console > IAM & Admin > Quotas; or the Cloud Quotas API (`gcloud beta quotas preferences create` is available in recent SDKs; check `gcloud beta quotas --help` before use).

Ask for what the capacity plan says for the next 6 months, not just today's shortfall.

### 4. Make it permanent

- Add the new value to the account/subscription baseline (AWS Service Quotas templates in Organizations apply requested quotas to new accounts).
- Add an alert at 80% usage: AWS Service Quotas integrates with CloudWatch alarms on usage metrics; Azure Monitor alert on quota usage; GCP Cloud Monitoring on `serviceruntime.googleapis.com/quota/allocation/usage`.

## Verification

- [ ] The original deployment/scale action succeeds
- [ ] Usage after deploy below 80% of new limit
- [ ] Alert configured and tested

## Rollback

Not applicable for increases. If you deleted resources to free quota, confirm nothing depended on them (owner sign-off in ticket).

## Evidence to keep

- Error text, timestamp, region
- Audit log check result (who launched the usage)
- Quota request ID and approved value
- Alert rule ID

Controls: NIST 800-53 CP-2(2) (capacity planning), SC-5 (resource availability), SI-4 (unusual usage).
