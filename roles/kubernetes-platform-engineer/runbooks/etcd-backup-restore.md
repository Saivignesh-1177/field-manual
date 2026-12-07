# Runbook: etcd snapshot and cluster backup restore

Purpose: back up and restore cluster state: etcd snapshots for self-managed control planes, and object/volume backups (Velero or managed backup) for any cluster including EKS, AKS and GKE.

Use when: scheduled backup verification, accidental deletion of namespaces/resources, cluster loss, ransomware or tampering, or migrating workloads to a rebuilt cluster.

## Which path?

| Cluster type | You can access etcd? | Path |
|---|---|---|
| EKS / AKS / GKE | No (provider runs etcd) | Part B: Velero / AKS Backup / Backup for GKE / AWS Backup for EKS |
| kubeadm / self-managed | Yes | Part A for full control plane state, plus Part B for namespace-level restore and volumes |

## Security notes (read first)

- An etcd snapshot contains every Secret in the cluster (encrypted only if encryption at rest was configured, and then the key is needed too). Treat snapshots as restricted data: encrypted storage, separate account/subscription/project, restricted access, immutable retention.
- Restoring old state can restore old RBAC bindings, old service account tokens and removed users. After a security-driven restore, re-apply current RBAC from git and rotate secrets.
- If the restore is because of compromise, restore into a clean, rebuilt cluster, not the compromised one.

---

## Part A: etcd (self-managed, kubeadm layout)

### A1. Snapshot

```bash
sudo ETCDCTL_API=3 etcdctl \
  --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  snapshot save /var/backups/etcd/etcd-$(date -u +%Y%m%dT%H%M%SZ).db

sudo etcdutl snapshot status /var/backups/etcd/<file>.db -w table        # hash, revision, keys, size
```

Ship off the node (encrypted) and keep the encryption-at-rest config (`EncryptionConfiguration` and KMS access) with it; without them, encrypted Secrets cannot be read after restore.

### A2. Restore (single control-plane node)

⚠️ Restoring replaces the cluster's state with the snapshot. Everything created after the snapshot is lost from the API (but may still exist in the cloud: load balancers, volumes).

1. Stop the API server and etcd by moving static pod manifests out:

```bash
sudo mkdir -p /etc/kubernetes/manifests-off
sudo mv /etc/kubernetes/manifests/kube-apiserver.yaml /etc/kubernetes/manifests/etcd.yaml /etc/kubernetes/manifests-off/
```

2. Check the snapshot is intact (preview), then restore it to a new data directory:

```bash
sudo etcdutl snapshot status /var/backups/etcd/<file>.db -w table
sudo etcdutl snapshot restore /var/backups/etcd/<file>.db --data-dir /var/lib/etcd-restore-<ts>
```

3. Point etcd at the restored data: edit `/etc/kubernetes/manifests-off/etcd.yaml`, change the `hostPath` path of the etcd data volume from `/var/lib/etcd` to `/var/lib/etcd-restore-<ts>`.

4. Move manifests back and wait:

```bash
sudo mv /etc/kubernetes/manifests-off/etcd.yaml /etc/kubernetes/manifests/
sudo mv /etc/kubernetes/manifests-off/kube-apiserver.yaml /etc/kubernetes/manifests/
kubectl get --raw='/readyz?verbose'
```

5. Restart kube-controller-manager, kube-scheduler and kubelets so they do not act on cached state (move their manifests out and back; `sudo systemctl restart kubelet` on nodes).

Multi-member etcd: restore every member from the same snapshot with `--name`, `--initial-cluster`, `--initial-advertise-peer-urls` set per member, as a new cluster. Follow the etcd disaster recovery documentation for your version.

---

## Part B: object and volume backup (any cluster)

### B1. Check backups exist and are healthy

```bash
velero backup get
velero backup describe <backup> --details | sed -n '1,60p'
velero backup logs <backup> | grep -iE 'error|warn' | head
velero schedule get
```

Managed alternatives: AKS Backup (`az dataprotection backup-instance list -g <rg> --vault-name <backup-vault>`), Backup for GKE (`gcloud beta container backup-restore backups list --project=<p> --location=<region> --backup-plan=<plan>`), AWS Backup for EKS (recovery points in the backup vault). Backup for GKE commands exist only under `gcloud beta` and `gcloud alpha`.

### B2. Restore test (monthly, non-destructive)

Restore one namespace under a new name, verify, delete.

```bash
velero restore create rt-<ns>-<date> --from-backup <backup> --include-namespaces <ns> --namespace-mappings <ns>:<ns>-rt
velero restore describe rt-<ns>-<date> --details
kubectl get all,pvc -n <ns>-rt
kubectl delete namespace <ns>-rt          # ⚠️ only the restore-test namespace
```

Watch for: restored Services of type LoadBalancer creating real cloud load balancers, restored Ingress hosts colliding with production, CronJobs that start running in the test namespace. Scale down or exclude these (`--exclude-resources`) in tests.

### B3. Real restore (namespace deleted or corrupted)

1. Freeze GitOps for the namespace (suspend the Flux Kustomization or disable Argo CD auto-sync) so it does not fight the restore.
2. If the namespace still exists in a bad state, decide: restore over it (Velero skips existing resources by default) or delete it first ⚠️.
3. Restore:

```bash
velero restore create <name> --from-backup <backup> --include-namespaces <ns>
velero restore describe <name> --details
```

4. Re-enable GitOps; let it reconcile config from git (git is the source of truth for manifests; the backup mainly matters for PV data and anything not in git).
5. Rotate Secrets if the incident was security-related.

### B4. Full cluster loss

1. Rebuild the cluster from IaC (same version, add-ons, policies).
2. Install Velero pointed at the same backup storage location with `spec.accessMode: ReadOnly` on the BackupStorageLocation, so the new cluster cannot overwrite or prune backups during recovery.
3. Restore namespaces in dependency order (platform namespaces, then data services, then apps).
4. Repoint DNS/traffic after verification.

## Verification

- [ ] `kubectl get --raw='/readyz?verbose'` healthy (Part A)
- [ ] Restored namespaces' workloads Running; PVC data checked by the app owner
- [ ] RBAC matches git (no stale bindings revived)
- [ ] Backups resume on schedule after restore

## Rollback

Part A: keep the original `/var/lib/etcd` directory untouched; to roll back, point the manifest back to it. Part B: delete the restored namespace and restore from a different backup.

## Evidence to keep

- Snapshot/backup IDs, hashes (`etcdutl snapshot status`), restore IDs and describe output
- Time to restore (for RTO metric)
- Issues found during the test

Controls: NIST 800-53 CP-9, CP-10, CP-4, SC-28, SC-12, IR-4.
