# Runbook: compromised pod

Purpose: contain a pod suspected of compromise, keep evidence, find out how far the attacker could reach, and recover cleanly.

Use when: runtime detection fires (reverse shell, cryptominer, unexpected binary, access to service account token or IMDS), a vulnerability is being exploited in a running image, or the SOC asks the platform team to act on a pod.

## Trigger

- Alert from GuardDuty EKS Runtime Monitoring / Defender for Containers / GKE threat detection / Falco / Tetragon, or
- SOC incident naming a pod, namespace or image.

## Preconditions

- Incident opened with SOC as incident lead; platform engineer acts on their direction.
- Cluster access with rights to label pods, create NetworkPolicies, cordon nodes, and read audit logs.
- Do NOT delete the pod or restart the deployment first. Deletion destroys memory, process and filesystem evidence.

## Steps

### 1. Record the starting state (5 min)

```bash
NS=<ns>; POD=<pod>; TS=$(date -u +%Y%m%dT%H%M%SZ); mkdir -p ir-$POD-$TS && cd ir-$POD-$TS
kubectl get pod $POD -n $NS -o yaml > pod.yaml
kubectl describe pod $POD -n $NS > describe.txt
kubectl get events -n $NS --sort-by=.lastTimestamp > events.txt
for c in $(kubectl get pod $POD -n $NS -o jsonpath='{.spec.containers[*].name}'); do
  kubectl logs $POD -n $NS -c $c --timestamps > logs-$c.txt
  kubectl logs $POD -n $NS -c $c --previous --timestamps > logs-$c-previous.txt 2>/dev/null
done
NODE=$(kubectl get pod $POD -n $NS -o jsonpath='{.spec.nodeName}'); echo $NODE > node.txt
kubectl get pod $POD -n $NS -o jsonpath='{range .status.containerStatuses[*]}{.name}{" "}{.imageID}{"\n"}{end}' > image-digests.txt
sha256sum * > evidence.sha256
```

### 2. Isolate network (keep it running)

Apply a quarantine policy that selects a label, then label the pod. NetworkPolicies are additive, so a deny-all policy only isolates the pod if no other policy allows its traffic. Check with `kubectl get networkpolicy -n $NS` and, if allow policies select the pod by its app labels, step 3 removes those labels.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: quarantine, namespace: <ns>}
spec:
  podSelector: {matchLabels: {quarantine: "true"}}
  policyTypes: [Ingress, Egress]
```

```bash
kubectl apply -f quarantine.yaml
kubectl label pod $POD -n $NS quarantine=true
```

If your CNI supports cluster-wide deny policies with priority (Cilium, Calico, Antrea), a higher-priority deny is more reliable than relying on label removal.

### 3. Remove from service, keep the pod

Changing the pod's labels so it no longer matches its ReplicaSet selector and Service selector orphans it: the controller starts a clean replacement and traffic stops reaching the compromised one.

```bash
kubectl get pod $POD -n $NS --show-labels
kubectl label pod $POD -n $NS app- --overwrite          # remove the label the Service/ReplicaSet select on (adjust key)
kubectl get endpointslices -n $NS -l kubernetes.io/service-name=<svc> -o wide   # pod IP gone from endpoints
```

The replacement runs the same image. If the image itself is malicious or exploitable, scale the deployment to 0 or roll to a fixed image (SOC decision, availability trade-off).

### 4. Stop scheduling on the node

```bash
kubectl cordon $NODE
```

If container escape is suspected (privileged pod, hostPath, kernel exploit indicators): treat the node as compromised. Snapshot its disk before anything else:

```bash
aws ec2 create-snapshot --volume-id <node-root-volume-id> --description "IR <incident-id> $NODE"
az snapshot create -g <node-rg> -n ir-<incident-id>-$NODE --source <node-os-disk-id>
gcloud compute snapshots create ir-<incident-id>-$NODE --source-disk=<disk> --source-disk-zone=<zone>
```

### 5. Capture runtime state (with SOC)

Options, least to most invasive:
- Read-only inspection with an ephemeral container (adds a container to the pod spec; record that you did it):
  `kubectl debug -it $POD -n $NS --image=busybox:1.36 --target=<container> -- sh` then `ps aux`, `ls -la /proc/*/exe`, `cat /proc/net/tcp`.
- Container checkpoint via kubelet checkpoint API (beta, needs feature enabled and node access) for memory and filesystem.
- Node-level capture through the runtime detection tool or `crictl` on the node (`crictl inspect <container-id>`, `crictl ps`).

### 6. Scope the blast radius

| Question | How |
|---|---|
| What could the pod's service account do? | `kubectl auth can-i --list --as=system:serviceaccount:$NS:<sa> -n $NS` |
| Did it use the API server? | API audit log: filter `user.username = system:serviceaccount:<ns>:<sa>` for the incident window |
| What cloud identity was bound to it, and what did that identity do? | Pod Identity / IRSA role → CloudTrail; Workload Identity → Entra sign-in logs + Activity Log; GKE → Cloud Audit Logs for the Google SA |
| Which secrets were mounted or readable? | `pod.yaml` volumes/env; RBAC on secrets in namespace |
| Could it reach node IMDS? | test from a debug pod on the same node; check node role CloudTrail activity |
| Lateral movement? | flow logs / CNI flow visibility (Hubble, Calico flow logs) from the pod IP |
| Same image elsewhere? | `kubectl get pods -A -o jsonpath='{range .items[*]}{.metadata.namespace}{" "}{.metadata.name}{" "}{.status.containerStatuses[*].imageID}{"\n"}{end}' \| grep <digest>` |

### 7. Credential rotation

Rotate every secret the pod could read and revoke cloud sessions for the bound identity (e.g. AWS: revoke active sessions on the role via an inline deny on `aws:TokenIssueTime`; Entra: revoke for the identity if supported; rotate any static keys). Deleting the pod invalidates its bound SA tokens.

### 8. Eradicate and recover (after SOC approval)

```bash
kubectl delete pod $POD -n $NS                                  # ⚠️ only after evidence captured
kubectl drain $NODE --ignore-daemonsets --delete-emptydir-data --dry-run=server
kubectl drain $NODE --ignore-daemonsets --delete-emptydir-data  # ⚠️ if node suspected
```

Replace the node (delete the instance; node group/pool recreates it). Patch the image or the vulnerable code path, rebuild, sign, redeploy. Close the gap that allowed it (PSA level, NetworkPolicy, RBAC, admission rule).

## Verification

- [ ] Quarantined pod has no network flows after isolation
- [ ] Replacement pods run a fixed, signed image
- [ ] No further detections from the namespace/node for 24h
- [ ] All reachable credentials rotated

## Rollback

Isolation steps are reversible (remove label/policy, uncordon) if the alert proves false positive; record the decision.

## Evidence to keep

- The `ir-<pod>-<ts>` folder with hashes
- Snapshot IDs, audit log exports, cloud log exports
- Timeline of every action you took (commands and times)

Controls: NIST 800-53 IR-4, IR-5, IR-6, AU-9, SI-4, SC-7, AC-2(3). NIST SP 800-61 Rev 3. NIST SP 800-190 (container security).
