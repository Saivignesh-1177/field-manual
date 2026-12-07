# Runbook: cluster minor version upgrade

Purpose: execute one cluster's Kubernetes minor version upgrade (control plane, add-ons, node pools) with checks at each step.

Use when: executing a ring from `templates/upgrade-plan.md`. Plan first; this runbook assumes compatibility checks in the plan are done.

## Trigger

Scheduled ring date for this cluster.

## Preconditions

- [ ] Upgrade plan approved; this cluster's ring is due; previous ring baked without issues
- [ ] Change record approved; app teams notified; no freeze in effect
- [ ] Backup completed in the last 24h (Velero / managed backup) and status `Completed`
- [ ] No deprecated API usage for APIs removed in the target version
- [ ] PDBs allow at least one disruption for multi-replica workloads
- [ ] Quota and subnet IPs for surge nodes
- [ ] Upgrade done through IaC where the cluster is IaC-managed (Terraform version variable), to avoid drift; CLI commands below show what the IaC does

## Steps

### 1. Pre-flight snapshot (10 min)

```bash
kubectl version
kubectl get nodes -o wide > pre-nodes.txt
kubectl get pods -A -o wide > pre-pods.txt
kubectl get pods -A --field-selector=status.phase!=Running,status.phase!=Succeeded   # fix or note anything already broken
kubectl get --raw /metrics | grep apiserver_requested_deprecated_apis
velero backup get | head -5
```

### 2. Upgrade the control plane

```bash
# EKS
aws eks list-insights --cluster-name <cluster> --filter categories=UPGRADE_READINESS   # preview: readiness findings
aws eks update-cluster-version --name <cluster> --kubernetes-version <target>   # ⚠️ one-way
aws eks describe-update --name <cluster> --update-id <update-id>              # poll until Successful
# AKS: control plane only first
az aks get-upgrades -g <rg> -n <cluster> -o table                             # preview: allowed targets
az aks upgrade -g <rg> -n <cluster> --kubernetes-version <target> --control-plane-only   # ⚠️ one-way
# GKE
gcloud container clusters upgrade <cluster> --region <region> --master --cluster-version <target>   # ⚠️ one-way
```

Check: `kubectl version` shows the server at the target; `kubectl get --raw='/readyz?verbose'` all ok.

### 3. Upgrade add-ons

```bash
# EKS managed add-ons (repeat for vpc-cni, coredns, kube-proxy, aws-ebs-csi-driver, eks-pod-identity-agent ...)
aws eks describe-addon-versions --kubernetes-version <target> --addon-name coredns --query 'addons[].addonVersions[].addonVersion' --output text
aws eks update-addon --cluster-name <cluster> --addon-name coredns --addon-version <version> --resolve-conflicts PRESERVE
```

AKS and GKE manage core add-ons with the control plane. Self-installed add-ons (ingress controller, cert-manager, policy engine, GitOps controller, observability agents) are upgraded through GitOps to the versions validated in ring 0.

### 4. Upgrade node pools (system pool first)

```bash
# EKS managed node group
aws eks update-nodegroup-version --cluster-name <cluster> --nodegroup-name <ng>
# AKS node pool, with surge
az aks nodepool update -g <rg> --cluster-name <cluster> -n <pool> --max-surge 33%
az aks nodepool upgrade -g <rg> --cluster-name <cluster> -n <pool> --kubernetes-version <target>
# GKE node pool
gcloud container clusters upgrade <cluster> --region <region> --node-pool <pool> --cluster-version <target>
```

Karpenter-managed nodes: update the AMI selector / EC2NodeClass and let drift replacement roll nodes, respecting disruption budgets.

Watch while it rolls:

```bash
kubectl get nodes -L kubernetes.io/os -o wide -w
kubectl get pods -A --field-selector=status.phase=Pending
kubectl get pdb -A -o json | jq -r '.items[] | select(.status.disruptionsAllowed==0) | "\(.metadata.namespace)\t\(.metadata.name)"'   # PDBs that will block drains
```

Stuck drain: usually a PDB with no allowed disruptions or a pod without a controller. Talk to the owning team; do not delete PDBs to force progress.

### 5. Verify

```bash
kubectl get nodes -o wide                                       # all on target version, Ready
kubectl get pods -A --field-selector=status.phase!=Running,status.phase!=Succeeded
kubectl get validatingwebhookconfigurations,mutatingwebhookconfigurations
kubectl -n <policy-engine-ns> get pods
kubectl auth can-i create pods --as=system:serviceaccount:<test-ns>:default -n <test-ns>
```

Security verification:
- [ ] Audit logs still arriving in SIEM (query for events after upgrade time)
- [ ] Runtime detection agent pods running on every node (DaemonSet desired = ready)
- [ ] Admission policy still blocks a known-bad test manifest (privileged pod in an app namespace)
- [ ] PSA labels unchanged

```bash
kubectl apply --dry-run=server -n <app-ns> -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata: {name: should-be-denied}
spec:
  containers:
  - name: c
    image: busybox:1.36
    securityContext: {privileged: true}
EOF
# expect: Error from server (Forbidden): ... violates PodSecurity ...
```

### 6. Close

Post completion in channel; update plan outcome log; update version currency metric.

## Rollback

Control plane minor upgrades cannot be downgraded on EKS, AKS or GKE. Options:
- Add-on issue: roll the add-on back to the previous compatible version.
- Node issue: stop the node pool upgrade; create a new node pool at the previous version (allowed within version skew) and move workloads; fix and resume.
- Control plane issue: provider support case; move traffic to another cluster/region; rebuild from IaC and restore from backup as last resort.

## Evidence to keep

- Pre/post node and pod lists
- Update IDs / operation IDs from the provider
- Security verification outputs
- Issues and fixes for the next ring

Controls: NIST 800-53 SI-2, SA-22, CM-3, CM-4, CP-9.
