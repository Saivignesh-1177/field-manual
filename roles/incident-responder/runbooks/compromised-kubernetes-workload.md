---
title: Compromised Kubernetes Workload
role: incident-responder
type: runbook
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Compromised Kubernetes Workload

Isolates a compromised pod without destroying it, checks whether the attacker reached the node, the service account or the cloud, and redeploys clean.

Use when: runtime security, EDR on nodes, or cloud findings show unexpected processes, outbound connections, mining or shell activity inside a pod.

ATT&CK: T1610 Deploy Container, T1611 Escape to Host, T1496 Resource Hijacking, T1609 Container Administration Command, T1552.007 Unsecured Credentials: Container API.

## Trigger

- Runtime alert (for example Falco, Defender for Containers, GuardDuty Runtime Monitoring) on a pod.
- Unexpected image, privileged pod, or exec into a pod in audit logs.
- Cost or CPU spike on a namespace with mining indicators.

## Preconditions

- `kubectl` access with rights to read pods, logs, events and to create NetworkPolicy in the namespace.
- The cluster's CNI enforces NetworkPolicy (Calico, Cilium, Azure NPM or equivalent). If it does not, isolate at the node or cloud security group level instead.
- Control plane audit logs are enabled (EKS: CloudWatch log group `/aws/eks/<cluster>/cluster`; AKS: diagnostic setting to Log Analytics, `AKSAudit` table in resource-specific mode).

## Steps

1. Confirm context and capture the pod state before changing anything:

   ```bash
   kubectl config current-context
   kubectl get pod <pod> -n <ns> -o wide                                   # node, IP, status
   kubectl get pod <pod> -n <ns> -o yaml > ir-<case-id>-pod.yaml           # image digest, SA, securityContext, volumes
   kubectl logs <pod> -n <ns> --all-containers --timestamps > ir-<case-id>-logs.txt
   kubectl logs <pod> -n <ns> --all-containers --previous --timestamps > ir-<case-id>-logs-prev.txt
   kubectl get events -n <ns> --sort-by=.lastTimestamp > ir-<case-id>-events.txt
   sha256sum ir-<case-id>-* > ir-<case-id>.sha256
   ```

2. Isolate the pod on the network. Label it, then apply a policy that selects the label and allows nothing:

   ```bash
   kubectl label pod <pod> -n <ns> ir-quarantine=true --overwrite
   ```

   `quarantine-netpol.yaml`:

   ```yaml
   apiVersion: networking.k8s.io/v1
   kind: NetworkPolicy
   metadata:
     name: ir-quarantine
     namespace: <ns>
   spec:
     podSelector:
       matchLabels:
         ir-quarantine: "true"
     policyTypes:
       - Ingress
       - Egress
   ```

   ```bash
   kubectl apply -f quarantine-netpol.yaml --dry-run=server     # validate
   kubectl apply -f quarantine-netpol.yaml
   ```

   NetworkPolicies are additive allows; if another policy already allows traffic to this pod, the quarantine policy does not cancel it. Check with `kubectl get networkpolicy -n <ns>` and, if needed, isolate at the node level.
3. Take the pod out of service but keep it running. If the Service and controller select on a label (for example `app`), remove that label from the pod. The controller starts a fresh replica and the Service stops sending traffic; the old pod stays for forensics:

   ```bash
   kubectl get pod <pod> -n <ns> --show-labels
   kubectl label pod <pod> -n <ns> app- --dry-run=server   # preview
   kubectl label pod <pod> -n <ns> app-          # ⚠️ use the label your selector actually uses; the controller starts a replacement
   ```

   The replacement runs the same image. If the image itself is malicious or vulnerable, scale the deployment to zero instead and accept the outage, with IC approval.
4. Stop new scheduling on the node and preserve it:

   ```bash
   kubectl cordon <node>                         # ⚠️ reversible with kubectl uncordon
   ```

   Snapshot the node's disk at the cloud layer (`aws ec2 create-snapshot` or `az snapshot create`, see [cheatsheet](../cheatsheet.md)). Collect container runtime state from the node if you have node access: `crictl ps`, `crictl inspect <container-id>`.
5. Check for escape and privilege. From the saved `pod.yaml` look for `privileged: true`, `hostPID`, `hostNetwork`, `hostPath` mounts, added capabilities (`SYS_ADMIN`, `SYS_PTRACE`). Any of these with attacker execution means treat the node as compromised (T1611).
6. Check what the service account could do:

   ```bash
   kubectl auth can-i --list --as=system:serviceaccount:<ns>:<service-account>
   kubectl get rolebindings,clusterrolebindings -A -o wide | grep <service-account>
   ```

   Then check cloud reach: IRSA or EKS Pod Identity role (AWS), or workload identity federated credential (Azure). Run the role's actions through CloudTrail or `AzureActivity` for the incident window.
7. Check the API server audit log for what the attacker did with the service account or via `exec`. AKS example:

   ```kusto
   AKSAudit
   | where TimeGenerated > ago(7d)
   | where tostring(User) has "<service-account>" or RequestUri has "/exec"
   | project TimeGenerated, Verb, User, RequestUri, SourceIps, ResponseStatus
   ```

   EKS: query the `/aws/eks/<cluster>/cluster` log group with CloudWatch Logs Insights for the service account username.
8. ⚠️ Eradicate after evidence is saved and forensics is done or declined:

   ```bash
   kubectl delete pod <pod> -n <ns>
   ```

   If the node was compromised, drain and replace it (`kubectl drain <node> --ignore-daemonsets --delete-emptydir-data`, then terminate through the node group). Rotate any secret mounted in the pod and any token the service account could read.
9. Recover: rebuild the image from a fixed base, redeploy by digest, add admission controls that block what was abused (privileged pods, unknown registries).

## Verification

- Quarantined pod has no successful egress (CNI flow logs or runtime tool).
- No further API calls by the service account outside expected patterns.
- Node replaced or confirmed clean; cordon removed only for clean nodes.
- Secrets that were mounted have new versions in use.

## Rollback

- `kubectl delete networkpolicy ir-quarantine -n <ns>` and `kubectl uncordon <node>` once cleared.
- Re-add the removed label only if the pod is cleared, which is rare; normally let the controller's new replica serve.

## Evidence to keep

- `pod.yaml`, logs, events, hashes from step 1.
- Node disk snapshot ID and runtime inspect output.
- API server audit log export and cloud log export for the service account's role.

## Escalate when

- Escape to host is confirmed or likely: all pods on that node are suspect; widen scope to the node's cloud identity.
- The service account had cluster-admin or secrets read across namespaces: treat the cluster as compromised.
- The workload's cloud role reached data stores: run [cloud-account-compromise](cloud-account-compromise.md).
