---
template: backup-and-dr-plan
owner: <workload-technical-owner> with <cloud-platform-team>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Backup and DR plan

Purpose: state, per workload, what is backed up, where copies live, how fast it must come back (RTO/RPO), how failover works, and when it was last proven.

Use when: before a Tier-1 or Tier-2 workload goes to production, after any architecture change, and after every DR test.

> Instructions: one plan per workload. RTO/RPO come from the business owner, not engineering. A plan without a dated, successful test is a draft. Ransomware is the main threat model: assume the attacker holds admin in the primary account/subscription.

## 1. Workload

| Field | Value |
|---|---|
| Workload | |
| Tier | 1 / 2 / 3 |
| Business owner (role) | |
| Technical owner (role) | |
| RTO (time to restore service) | |
| RPO (max data loss) | |
| Primary region | |
| DR region | |
| DR pattern | backup-restore / pilot light / warm standby / active-active |

## 2. Components and backup method

| Component | Store type | Backup method | Frequency | Retention | Copy location | Immutable? |
|---|---|---|---|---|---|---|
| | | | | | | |

> Immutable means Azure Backup immutable vault (locked), AWS Backup Vault Lock (compliance mode) or Object Lock, GCP backup vault with enforced retention / bucket retention lock. Soft delete alone is not immutable.

## 3. Isolation from the primary admin plane

- [ ] Backup copies in a separate account/subscription/project with different admins
- [ ] Production admins cannot delete or shorten retention on the copy vault
- [ ] Copy vault encryption key not deletable by production admins
- [ ] MUA / resource guard (Azure) or Vault Lock (AWS) or retention lock (GCP) enabled

## 4. Failover procedure (summary)

> Detailed steps live in the runbook. Here: order of operations and who decides.

| Step | Action | Owner | Time budget |
|---|---|---|---|
| 1 | Declare DR (decision criteria below) | Incident commander | |
| 2 | | | |

Decision criteria for declaring DR: <e.g. primary region unavailable > 30 min with no ETA, or data corruption confirmed>.

## 5. Dependencies

| Dependency | Available in DR region? | Notes |
|---|---|---|
| Identity (Entra / IAM Identity Center / Cloud Identity) | | |
| DNS | | |
| Secrets / keys | | |
| Container registry / images | | |
| Third-party APIs (allow-listed IPs?) | | |

## 6. Test history

| Date | Type (restore / failover / tabletop) | RTO achieved | RPO achieved | Pass? | Issues | Report link |
|---|---|---|---|---|---|---|

---

## Worked example (fictional)

| Field | Value |
|---|---|
| Workload | order-api |
| Tier | 1 |
| RTO / RPO | 1 h / 15 min |
| Primary / DR | AWS eu-west-1 / eu-central-1 |
| Pattern | warm standby |

| Component | Store | Method | Frequency | Retention | Copy | Immutable |
|---|---|---|---|---|---|---|
| Orders DB | Aurora PostgreSQL | Aurora Global Database + AWS Backup snapshots | continuous replication; snapshots daily | 35 days | backup account `<account-id>` eu-central-1 | Vault Lock compliance mode, 35 d min |
| Receipts | S3 | Cross-Region Replication + versioning | continuous | 90 days noncurrent | DR bucket in backup account | Object Lock governance 30 d |
| App | ECS on Fargate | images in ECR with replication to DR region | on push | last 50 images | ECR eu-central-1 | tag immutability on |
| Config | SSM Parameter Store, Secrets Manager | Secrets Manager replica secrets; Parameter Store via Terraform | on change | n/a | eu-central-1 | n/a |

Failover summary: incident commander declares DR → promote Aurora secondary cluster (global database failover) → scale ECS service in DR from 2 to 12 tasks → Route 53 failover record flips on health check or manually → verify synthetic checkout.

Last test: 2026-10-14, failover. RTO 41 min, RPO 0 min (managed failover). Issue found: payment provider allow-list did not include DR NAT gateway IPs; added and retested.

## Done when

- [ ] RTO/RPO signed off by business owner
- [ ] Every data component has a backup row with an immutable copy outside the primary admin plane
- [ ] Section 5 dependencies all "yes" or have a written workaround
- [ ] At least one successful test in the last 6 months (Tier 1) or 12 months (Tier 2)
- [ ] Runbook linked and rehearsed by someone other than its author

Controls: NIST 800-53 CP-2, CP-4, CP-6, CP-7, CP-9, CP-10. CIS Controls v8 11.1 to 11.5 (data recovery).
