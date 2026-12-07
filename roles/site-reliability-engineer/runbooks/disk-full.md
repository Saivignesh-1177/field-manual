# Runbook: disk full

Purpose: free disk space on a host, node or volume safely, find what filled it, and stop it recurring.

Use when: `predict_linear` disk alert, `NodeDiskPressure` condition, `No space left on device` errors, database or log volume above 90%.

## Trigger

Filesystem usage > 90%, or projected full within 4 hours, or writes failing (thresholds are suggested defaults, tune to your environment).

## Preconditions

- Shell on the host (SSM / IAP / Bastion) or `kubectl debug` access to the node.
- Know if the disk holds data that must not be deleted (database, queue, audit logs).

## Steps

### 1. What is full (bytes or inodes)?

```bash
df -h
df -i                                                  # 100% IUse with free bytes = millions of small files
```

### 2. Security check before deleting anything (2 min)

A disk filling fast can be: log flood from an attack, an attacker staging data for exfiltration, or a cryptominer writing files. Look before you delete.

```bash
sudo find / -xdev -type f -mmin -60 -size +100M -printf '%TY-%Tm-%Td %TH:%TM %s %p\n' 2>/dev/null | sort | tail -20   # big files written in last hour
sudo find /tmp /var/tmp /dev/shm -xdev -type f -mmin -120 2>/dev/null | head -50                       # recent files in world-writable dirs
```

Unexpected archives (`.tar`, `.zip`, `.7z`) of application data, binaries in `/tmp`, or a log full of auth failures: stop, call SOC, snapshot the volume before cleanup.

### 3. Find what grew

```bash
sudo du -xh --max-depth=1 / 2>/dev/null | sort -rh | head -15
sudo du -xh --max-depth=2 /var 2>/dev/null | sort -rh | head -15
sudo lsof +L1 2>/dev/null | awk 'NR==1 || $7 > 104857600'       # deleted files still held open (>100 MB)
journalctl --disk-usage
```

### 4. Free space (least risky first)

| Source | Action |
|---|---|
| Deleted-but-open files | restart the holding process (space returns), or truncate via `/proc/<pid>/fd/<fd>`: `: > /proc/<pid>/fd/<fd>` ⚠️ |
| systemd journal | `sudo journalctl --vacuum-size=500M` |
| Rotated logs | `sudo find /var/log -name '*.gz' -mtime +7 -print` (review) then add `-delete` ⚠️ |
| Package cache | `sudo apt-get clean` / `sudo dnf clean all` |
| Container images (node) | `sudo crictl rmi --prune` ⚠️ removes unused images |
| Docker host | `docker system df` then `docker system prune` ⚠️ (add `-a` only if you mean all unused images) |
| Core dumps | `sudo find /var/crash /var/lib/systemd/coredump -type f -print` (review) then remove ⚠️ |

Never delete: database data files, write-ahead logs (`pg_wal`, binlogs) by hand, audit logs required for retention, anything under investigation.

### 5. Kubernetes node specifics

```bash
kubectl describe node <node> | grep -A5 Conditions
kubectl get pods -A --field-selector spec.nodeName=<node> -o wide
kubectl debug node/<node> -it --image=busybox -- chroot /host df -h        # shell on node via debug pod
```

Pods evicted for `ephemeral-storage`: set `resources.limits.ephemeral-storage` on the noisy workload; move large writes to a volume.

### 6. Volumes (database, PVC, cloud disk)

Grow the volume rather than delete data:

```bash
kubectl patch pvc <pvc> -n <ns> -p '{"spec":{"resources":{"requests":{"storage":"<new-size>Gi"}}}}'   # StorageClass must allowVolumeExpansion
aws ec2 modify-volume --volume-id <vol-id> --size <new-size-gib>      # then grow the partition/filesystem in the OS
az disk update -g <rg> -n <disk> --size-gb <new-size>                 # some disk types need the VM deallocated
gcloud compute disks resize <disk> --zone <zone> --size <new-size>GB
sudo growpart /dev/<disk> <partition-number> && sudo resize2fs /dev/<partition>   # ext4; xfs uses: sudo xfs_growfs <mountpoint>
```

Managed DB: enable storage autoscaling (RDS `--max-allocated-storage`, Azure flexible server storage autogrow, Cloud SQL automatic storage increase) with a cap.

### 7. Prevent

- Log rotation by size, not only by time; app log level not left on DEBUG.
- Alerts on `predict_linear(...[6h], 4*3600) < 0` (page) and > 80% (ticket).
- Ephemeral storage limits on pods; image GC thresholds on nodes.

## Verification

- [ ] Usage < 80% and not growing abnormally
- [ ] Application writes succeed; error rate normal
- [ ] Root cause ticket raised

## Rollback

Deleted data cannot be rolled back; this is why step 2 and the "never delete" list exist. Volume expansions are one-way (cannot shrink).

## Evidence to keep

- `df`/`du` output before and after
- List of what was removed
- Security check result; snapshot ID if taken

Controls: NIST 800-53 AU-5 (response to audit logging process failures, e.g. storage full), AU-4 (audit log storage capacity), SC-5, SI-4.
