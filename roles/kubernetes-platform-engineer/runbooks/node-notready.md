# Runbook: node NotReady

Purpose: restore cluster capacity when one or more nodes go NotReady, decide quickly between fixing and replacing, and rule out a security cause.

Use when: `kubectl get nodes` shows `NotReady` or `Unknown`, an alert on node readiness fires, or pods are stuck `Terminating`/`Pending` because of node loss.

## Trigger

Node Ready condition false or unknown for > 2 minutes.

## Preconditions

- Cluster admin (platform) access; cloud access to the node group / VM scale set / instance group.
- Know whether the node pool is managed (auto-repair available) or self-managed.

## Steps

### 1. How many, which pool, which zone? (2 min)

```bash
kubectl get nodes -o wide -L topology.kubernetes.io/zone,node.kubernetes.io/instance-type
kubectl get nodes --no-headers | awk '$2!="Ready"{print $1}'
```

| Pattern | Likely cause |
|---|---|
| One node | node-level: kubelet, disk, memory, kernel, instance failure |
| All nodes in one zone | zone or network issue (check provider health) |
| All nodes of one pool after a change | node image, bootstrap/user data, CNI or node IAM role change |
| Every node | control plane, CNI, or credentials (node role / certificates) |

### 2. Read the conditions

```bash
kubectl describe node <node> | sed -n '/Conditions:/,/Addresses:/p'
kubectl get events -A --field-selector involvedObject.kind=Node,involvedObject.name=<node> --sort-by=.lastTimestamp | tail
kubectl get lease <node> -n kube-node-lease -o jsonpath='{.spec.renewTime}{"\n"}'   # last kubelet heartbeat
```

| Condition | Meaning |
|---|---|
| `Ready=Unknown`, "Kubelet stopped posting node status" | kubelet dead or node unreachable |
| `MemoryPressure=True` | memory exhausted; evictions happening |
| `DiskPressure=True` | node disk or image fs full (`../../site-reliability-engineer/runbooks/disk-full.md`) |
| `PIDPressure=True` | process count exhausted (fork bomb or leak) |
| `NetworkUnavailable=True` | CNI not configured on node |

### 3. Security check (2 min)

- PIDPressure or CPU pegged on a node with little scheduled work: possible cryptominer or fork bomb from a compromised pod. Check runtime detection alerts for that node.
- Nodes in a pool going NotReady right after a change to node IAM role, user data or launch template made outside the pipeline: check the audit log for who changed it.
- If anything looks malicious, follow `compromised-pod.md` (snapshot before replacing).

### 4. Look at the node

```bash
# Instance status from the cloud
aws ec2 describe-instance-status --instance-ids <instance-id> --include-all-instances
az vmss get-instance-view -g <node-rg> -n <vmss> --instance-id <n>
gcloud compute instances describe <node> --zone <zone> --format="value(status)"
# Node shell if the API can still schedule a debug pod there
kubectl debug node/<node> -it --image=busybox:1.36 -- chroot /host sh -c 'systemctl status kubelet --no-pager; journalctl -u kubelet -n 50 --no-pager; df -h; free -m'
# If the API cannot reach the node: SSM / serial console (see cloud-engineer runbook vm-instance-unreachable.md)
```

Common kubelet log causes: expired/rotated certificates, cannot reach API server (security group/NSG/firewall change), container runtime down, disk full, node IAM role lost permissions (EKS: node cannot authenticate).

### 5. Fix or replace

Prefer replacing over repairing: nodes are cattle.

```bash
kubectl cordon <node>
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --dry-run=server
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --timeout=10m      # ⚠️
```

Then remove the instance so the pool replaces it:

```bash
aws ec2 terminate-instances --instance-ids <instance-id> --dry-run                # check permissions
aws ec2 terminate-instances --instance-ids <instance-id>                          # ⚠️ ASG launches a replacement
az vmss delete-instances -g <node-rg> -n <vmss> --instance-ids <n>                # ⚠️ AKS node; prefer az aks nodepool operations where possible
gcloud compute instance-groups managed recreate-instances <mig> --instances=<node> --zone <zone>   # ⚠️
kubectl delete node <node>                                                        # ⚠️ clean up the Node object if it lingers
```

Managed auto-repair (EKS node monitoring agent + auto repair, AKS node auto-repair, GKE auto-repair) may already be doing this; check before acting twice.

### 6. Stuck pods

Pods on a NotReady node stay `Terminating` until the node is gone. StatefulSet pods will not be rescheduled until the old pod is confirmed gone (protects against two writers). Once you are sure the node is dead and its volumes detached:

```bash
kubectl delete pod <pod> -n <ns> --grace-period=0 --force       # ⚠️ only when node confirmed down; risk of split brain for stateful apps
```

On v1.28+ you can also mark the node `out-of-service` so volumes detach: `kubectl taint nodes <node> node.kubernetes.io/out-of-service=nodeshutdown:NoExecute` ⚠️ (only for confirmed shut-down nodes).

## Verification

- [ ] All nodes Ready; capacity back to expected count
- [ ] No pods Pending for lack of resources
- [ ] StatefulSets healthy, PVs attached once
- [ ] Root cause recorded (and node pool change reverted if it was the trigger)

## Rollback

If a pool-wide change caused it: revert the launch template / node image / pool config through IaC and roll the pool.

## Evidence to keep

- Node conditions and kubelet logs (before replacement)
- Instance IDs removed, replacements
- Security check result

Controls: NIST 800-53 CP-10, SI-4, IR-4, CM-3.
