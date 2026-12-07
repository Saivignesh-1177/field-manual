# Runbook: DR failover test

Purpose: prove that a workload can run from its DR region within its RTO/RPO, and that security controls survive the move.

Use when: scheduled DR test (Tier 1 every 6 months, Tier 2 yearly; suggested default, tune to your environment), after a major architecture change, or before signing off a new backup and DR plan.

## Trigger

Calendar entry from the DR plan, or a change that invalidates the last test.

## Preconditions

- [ ] Backup and DR plan (`templates/backup-and-dr-plan.md`) current, RTO/RPO agreed
- [ ] Test type agreed: planned switchover (no data loss, reversible) or simulated disaster (isolate primary)
- [ ] Change request approved; business owner informed; customer comms ready if user-visible
- [ ] Test window, incident commander, scribe, and go/no-go owner named (roles)
- [ ] Rollback (failback) path written and checked
- [ ] Clock: one shared timer for RTO; record T0 when "disaster" is declared

## Steps

### 1. Baseline (T-30 min)

- Record replication lag / last recovery point for each data store.
- Run the synthetic check against primary and save the result.

```bash
aws rds describe-global-clusters --global-cluster-identifier <global-cluster> --query 'GlobalClusters[].GlobalClusterMembers[].[DBClusterArn,IsWriter]' --output table
az sql failover-group show -g <rg> -s <primary-server> -n <failover-group> --query "{role:replicationRole,state:replicationState}"
gcloud sql instances describe <replica> --format="value(replicaConfiguration,state)"
```

### 2. Declare (T0)

Scribe records T0. Freeze deploys to the workload in both regions.

### 3. Fail over data tier

Prefer the planned, no-data-loss operation for routine tests:

| Platform | Planned (no loss) | Unplanned (possible loss) ⚠️ |
|---|---|---|
| Aurora Global Database | `aws rds switchover-global-cluster --global-cluster-identifier <g> --target-db-cluster-identifier <dr-cluster-arn>` | `aws rds failover-global-cluster --global-cluster-identifier <g> --target-db-cluster-identifier <dr-cluster-arn> --allow-data-loss` |
| Azure SQL failover group | `az sql failover-group set-primary -g <rg> -s <dr-server> -n <fg>` | `az sql failover-group set-primary -g <rg> -s <dr-server> -n <fg> --allow-data-loss` |
| Cloud SQL cross-region replica | `gcloud sql instances switchover <dr-replica>` (Enterprise Plus) | `gcloud sql instances promote-replica <dr-replica>` (breaks replication) |
| Storage (Azure GRS) | n/a | `az storage account failover -n <account> -g <rg>` (account becomes LRS after) |

Wait for the operation to finish and confirm the DR side is writer/primary.

### 4. Fail over compute

- Scale DR compute to production size (ECS/AKS/GKE/VMSS/MIG). Confirm images present in the DR registry.
- Confirm secrets/keys resolve in DR (Key Vault paired region access, Secrets Manager replicas, Secret Manager replication policy).

### 5. Fail over traffic

- DNS: Route 53 failover record, Azure Traffic Manager / Front Door origin priority, GCP Cloud DNS routing policy or global load balancer backend.
- Lower TTLs must have been set in advance (at least 1 TTL period before T0).

### 6. Verify and record RTO

Run the synthetic check against DR. Scribe records T(service restored). RTO achieved = T(restored) − T0. RPO achieved = last committed write in DR vs last write in primary.

### 7. Security checks in DR (do not skip)

- [ ] WAF and DDoS protection in front of DR endpoints
- [ ] Private endpoints / PrivateLink used; no public data endpoints that the primary did not have
- [ ] Audit logs from DR resources arriving in the central log store
- [ ] Threat detection (GuardDuty / Defender / SCC) enabled in DR region
- [ ] Break-glass and admin access work in DR (PIM, permission sets)
- [ ] TLS certificates valid for DR hostnames
- [ ] Third-party allow-lists include DR egress IPs

### 8. Failback

Repeat steps 3 to 5 in reverse at an agreed time. Re-establish replication and confirm lag back to normal before closing.

## Verification

- [ ] RTO and RPO within target
- [ ] All section 7 checks pass
- [ ] Replication healthy after failback

## Rollback

If DR fails verification before traffic moves: abort, keep primary. If traffic has moved and DR is unhealthy: switch DNS back first (fastest), then data tier with the planned operation.

## Evidence to keep

- Timeline with T0 and every milestone
- Command output for each failover operation
- Synthetic check results (primary baseline, DR, after failback)
- Issues list with owners and dates
- Updated test history row in the backup and DR plan

Controls: NIST 800-53 CP-4 (contingency plan testing), CP-7, CP-10, IR-3. DORA (EU Digital Operational Resilience Act) testing requirements apply to EU financial entities; not to be confused with DORA delivery metrics.
