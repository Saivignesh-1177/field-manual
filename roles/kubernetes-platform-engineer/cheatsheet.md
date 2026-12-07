# Kubernetes Platform Engineer: cheatsheet

Purpose: kubectl, helm, cloud CLI and jq lines for running, auditing and fixing Kubernetes clusters.

Use when: triaging a cluster, auditing security posture, onboarding a tenant or preparing an upgrade. Replace `<placeholders>`. Read-only unless marked ⚠️.

---

## 0. Context first

```bash
kubectl config current-context                     # which cluster the next command hits
kubectl config get-contexts
kubectl auth whoami                                # who the API server thinks you are (v1.28+ GA)
kubectl version                                     # client and server versions (keep skew within ±1 minor)
```

## 1. Get credentials (managed clusters)

```bash
aws eks update-kubeconfig --name <cluster> --region <region>
az aks get-credentials -g <rg> -n <cluster>          # then kubelogin for Entra-integrated clusters: kubelogin convert-kubeconfig -l azurecli
gcloud container clusters get-credentials <cluster> --region <region>
```

## 2. Cluster health

```bash
kubectl get nodes -o wide
kubectl get nodes --no-headers | awk '$2!="Ready"'                       # not ready nodes
kubectl get pods -A --field-selector=status.phase!=Running,status.phase!=Succeeded
kubectl get pods -n kube-system -o wide
kubectl get --raw='/readyz?verbose' | tail -20                           # API server readiness checks
kubectl get events -A --field-selector type=Warning --sort-by=.lastTimestamp | tail -30
kubectl top nodes
```

## 3. Security audit queries

```bash
# Who can do anything? (human and SA bindings to cluster-admin)
kubectl get clusterrolebindings -o json | jq -r '.items[] | select(.roleRef.name=="cluster-admin") | .metadata.name as $b | .subjects[]? | "\($b)\t\(.kind)\t\(.name)"'

# Can this identity do X? (impersonation needs RBAC to impersonate)
kubectl auth can-i --list --as=system:serviceaccount:<ns>:<sa> -n <ns>
kubectl auth can-i create pods/exec --as=<user> -n <ns>
kubectl auth can-i get secrets --as=system:serviceaccount:<ns>:<sa> -A

# Roles with wildcard verbs or resources
kubectl get clusterroles,roles -A -o json | jq -r '.items[] | select(any(.rules[]?; (.verbs // [] | index("*")) or (.resources // [] | index("*")))) | "\(.kind)\t\(.metadata.namespace // "-")\t\(.metadata.name)"'

# Privileged / host-namespace / hostPath pods
kubectl get pods -A -o json | jq -r '.items[] | select(
  (.spec.hostNetwork==true) or (.spec.hostPID==true) or (.spec.hostIPC==true) or
  any(.spec.volumes[]?; .hostPath) or
  any(.spec.containers[]; .securityContext.privileged==true)
) | "\(.metadata.namespace)\t\(.metadata.name)"'

# Containers running as root (no runAsNonRoot at pod or container level)
kubectl get pods -A -o json | jq -r '.items[] | select((.spec.securityContext.runAsNonRoot // false) != true) | select(any(.spec.containers[]; (.securityContext.runAsNonRoot // false) != true)) | "\(.metadata.namespace)\t\(.metadata.name)"'

# Pod Security Admission labels per namespace
kubectl get ns -L pod-security.kubernetes.io/enforce,pod-security.kubernetes.io/warn,pod-security.kubernetes.io/audit

# Namespaces with no NetworkPolicy
comm -23 <(kubectl get ns -o name | cut -d/ -f2 | sort) <(kubectl get networkpolicy -A --no-headers | awk '{print $1}' | sort -u)

# Pods that automount SA tokens
kubectl get pods -A -o json | jq -r '.items[] | select(.spec.automountServiceAccountToken != false) | "\(.metadata.namespace)\t\(.metadata.name)\t\(.spec.serviceAccountName)"' | head -50

# Images not from allowed registries
kubectl get pods -A -o jsonpath='{range .items[*]}{range .spec.containers[*]}{.image}{"\n"}{end}{end}' | sort -u | grep -vE '^(<registry1>|<registry2>)/'

# Images referenced by tag instead of digest
kubectl get pods -A -o jsonpath='{range .items[*]}{range .spec.containers[*]}{.image}{"\n"}{end}{end}' | sort -u | grep -v '@sha256:'

# Admission webhooks (failurePolicy matters)
kubectl get validatingwebhookconfigurations,mutatingwebhookconfigurations -o custom-columns=NAME:.metadata.name,FAIL:.webhooks[*].failurePolicy
kubectl get validatingadmissionpolicies,validatingadmissionpolicybindings     # in-tree CEL policies (GA in v1.30)
```

## 4. Pod Security Admission

```bash
# Dry-run: what would break if we enforce restricted? (server-side, no change made)
kubectl label --dry-run=server --overwrite ns <ns> pod-security.kubernetes.io/enforce=restricted
# Enforce baseline, warn and audit at restricted
kubectl label --overwrite ns <ns> pod-security.kubernetes.io/enforce=baseline pod-security.kubernetes.io/warn=restricted pod-security.kubernetes.io/audit=restricted
```

## 5. Workload triage

```bash
kubectl describe pod <pod> -n <ns>
kubectl logs <pod> -n <ns> -c <container> --previous --tail=100
kubectl get pod <pod> -n <ns> -o jsonpath='{.status.containerStatuses[*].lastState}'
kubectl debug -it <pod> -n <ns> --image=busybox:1.36 --target=<container>   # ephemeral debug container sharing process namespace
kubectl debug node/<node> -it --image=busybox:1.36                         # node shell; host fs at /host
kubectl rollout status deployment/<name> -n <ns>
kubectl rollout restart deployment/<name> -n <ns>                          # ⚠️ restarts all pods (rolling)
```

## 6. Nodes

```bash
kubectl describe node <node> | sed -n '/Conditions:/,/Addresses:/p'
kubectl cordon <node>                                                       # stop new scheduling
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --dry-run=server   # preview
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --timeout=10m      # ⚠️ evicts pods (respects PDBs)
kubectl uncordon <node>
kubectl get pdb -A                                                          # PDBs with ALLOWED DISRUPTIONS 0 will block drains
```

## 7. Helm

```bash
helm list -A
helm history <release> -n <ns>
helm get values <release> -n <ns> --all
helm diff upgrade <release> <chart> -n <ns> -f values.yaml                 # needs helm-diff plugin
helm upgrade --install <release> <chart> --version <x.y.z> -n <ns> -f values.yaml --atomic --timeout 10m --dry-run=server   # Helm 4 renames --atomic to --rollback-on-failure
helm template <release> <chart> --version <x.y.z> -f values.yaml | kubectl apply --dry-run=server -f -   # server-side validation incl. admission
helm rollback <release> <revision> -n <ns> --dry-run                         # preview
```

## 8. Upgrade prep

```bash
aws eks describe-cluster --name <cluster> --query 'cluster.[version,platformVersion]'
aws eks list-insights --cluster-name <cluster> --filter categories=UPGRADE_READINESS   # deprecated API usage and add-on compatibility
aws eks describe-addon-versions --kubernetes-version <next> --addon-name vpc-cni --query 'addons[].addonVersions[0].addonVersion'
az aks get-upgrades -g <rg> -n <cluster> -o table
az aks nodepool get-upgrades -g <rg> --cluster-name <cluster> --nodepool-name <pool>
gcloud container get-server-config --region <region> --format="yaml(channels)"
gcloud container clusters describe <cluster> --region <region> --format="value(currentMasterVersion,releaseChannel.channel)"
kubectl get --raw /metrics | grep apiserver_requested_deprecated_apis       # deprecated APIs actually being called
pluto detect-all-in-cluster                                                 # deprecated/removed API versions (Fairwinds pluto)
```

## 9. Backup (Velero)

```bash
velero backup get
velero backup describe <backup> --details
velero backup create <name> --include-namespaces <ns> --wait
velero restore create --from-backup <backup> --include-namespaces <ns> --namespace-mappings <ns>:<ns>-restore-test   # restore into a different namespace
velero restore describe <restore> --details
```

## 10. NetworkPolicy starters

```yaml
# default deny all ingress and egress in a namespace
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: default-deny, namespace: <ns>}
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
# allow DNS egress to kube-dns (CoreDNS)
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: allow-dns, namespace: <ns>}
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: kube-system}}
      podSelector: {matchLabels: {k8s-app: kube-dns}}
    ports: [{protocol: UDP, port: 53}, {protocol: TCP, port: 53}]
```

## 11. Image signature check

```bash
cosign verify <registry>/<image>@sha256:<digest> --certificate-identity-regexp '^https://github.com/<org>/' --certificate-oidc-issuer https://token.actions.githubusercontent.com
cosign tree <registry>/<image>@sha256:<digest>                     # signatures, attestations, SBOMs attached
```

## 12. Decisions

| Situation | Do | Do not |
|---|---|---|
| Team blocked by PSA | Fix the manifest (securityContext); time-boxed exception namespace if truly needed | Label namespace `privileged` permanently |
| Need cloud access from pod | Workload identity bound to one SA | Mount cloud keys as a Secret or use node role |
| Webhook down, all deploys failing | Scope or temporarily set failurePolicy per runbook | Delete the webhook config without recording it |
| Suspicious pod | Isolate with NetworkPolicy, capture, then delete | `kubectl delete pod` first |
| Upgrade pending, deprecated APIs found | Fix manifests and charts first | Upgrade and hope |
