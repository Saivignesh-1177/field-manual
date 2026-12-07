---
template: namespace-onboarding
owner: <kubernetes-platform-team>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Namespace onboarding

Purpose: give a team a namespace that is isolated, governed and ready to deploy into, through one reviewed PR.

Use when: a new team or service needs space on a shared cluster.

> Instructions: the requesting team fills section 1 and opens a PR to the platform GitOps repo with the manifests from section 3 (generated from this template). The platform team reviews section 2 choices. Everything is created by GitOps; nobody runs `kubectl create namespace` by hand.

## 1. Request

| Field | Value |
|---|---|
| Namespace name | `<team>-<app>-<env>` |
| Cluster(s) | |
| Owning team | |
| Owner group (IdP) for edit access | |
| Read-only group | |
| Tier | 1 / 2 / 3 |
| Data class | public / internal / confidential / restricted |
| Internet-facing? | no / yes (via shared gateway) |
| Needs to call | other namespaces, cloud services, external FQDNs |
| Cloud access needed | none / which services (workload identity) |
| Expected resources | CPU, memory, storage, pod count |
| Pod Security level | restricted (default) / baseline (justify) |

## 2. Platform decisions

| Item | Default | Chosen | Reason if not default |
|---|---|---|---|
| PSA enforce | restricted | | |
| Egress | default deny + DNS + listed destinations | | |
| Ingress | default deny + gateway namespace | | |
| Quota | from tier table | | |
| Node pool | general | | |
| Workload identity | one SA per app, bound to one cloud identity | | |
| Image signature enforcement | enforce (Tier 1), audit (others) | | |

## 3. Manifests (generated)

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: <ns>
  labels:
    owner: <team>
    tier: "<1|2|3>"
    data-class: <class>
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/audit: restricted
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata: {name: team-edit, namespace: <ns>}
roleRef: {apiGroup: rbac.authorization.k8s.io, kind: ClusterRole, name: edit}
subjects:
- {apiGroup: rbac.authorization.k8s.io, kind: Group, name: "<idp-group-id-or-name>"}
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata: {name: team-view, namespace: <ns>}
roleRef: {apiGroup: rbac.authorization.k8s.io, kind: ClusterRole, name: view}
subjects:
- {apiGroup: rbac.authorization.k8s.io, kind: Group, name: "<idp-readonly-group>"}
---
apiVersion: v1
kind: ResourceQuota
metadata: {name: quota, namespace: <ns>}
spec:
  hard:
    requests.cpu: "<n>"
    requests.memory: <n>Gi
    limits.memory: <n>Gi
    pods: "<n>"
    services.loadbalancer: "0"
    services.nodeports: "0"
    persistentvolumeclaims: "<n>"
---
apiVersion: v1
kind: LimitRange
metadata: {name: defaults, namespace: <ns>}
spec:
  limits:
  - type: Container
    default: {memory: 512Mi}
    defaultRequest: {cpu: 100m, memory: 256Mi}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: default-deny, namespace: <ns>}
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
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
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: allow-from-gateway, namespace: <ns>}
spec:
  podSelector: {matchLabels: {expose: "true"}}
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: <gateway-namespace>}}
---
apiVersion: v1
kind: ServiceAccount
metadata: {name: default, namespace: <ns>}
automountServiceAccountToken: false
```

> The built-in `edit` ClusterRole allows reading Secrets and `pods/exec` in the namespace. For prod namespaces, bind a custom role without `pods/exec` and give exec through JIT elevation.

## 4. Handover to the team

- Kubeconfig / access instructions (SSO login, no static credentials)
- Paved-path Helm chart or Kustomize base with securityContext already set (`runAsNonRoot`, `readOnlyRootFilesystem`, `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]`, `seccompProfile: RuntimeDefault`)
- How to request egress to a new destination (PR to `allow-egress-*` policy)
- How to request workload identity
- Where audit/runtime alerts for their namespace go

---

## Worked example (fictional)

| Field | Value |
|---|---|
| Namespace | `fraud-scoring-prod` |
| Cluster | `eks-shared-prod-euw1` |
| Owning team | Fraud Engineering |
| Tier | 1 |
| Data class | confidential |
| Internet-facing | no (called by `checkout-prod` only) |
| Needs to call | `features-prod` on 8080; DynamoDB; `api.<vendor>.example` 443 |
| Cloud access | DynamoDB table `fraud-features` read; S3 `fraud-models` read |
| Expected | 24 vCPU requests, 48 Gi, 40 pods |
| PSA | restricted |

Platform decisions:
- Egress: DNS; `features-prod` pods with `app=features-api` on 8080; external FQDN via the egress gateway (FQDN policy in the CNI) for `api.<vendor>.example`; DynamoDB and S3 through VPC gateway endpoints (CIDR-based egress allow to the prefix lists).
- Ingress: from `checkout-prod` namespace, pods `app=checkout-api`, port 8443 only.
- Workload identity: EKS Pod Identity association for SA `fraud-scorer` → IAM role `fraud-scorer-prod` with `dynamodb:GetItem`, `dynamodb:Query` on one table ARN, `s3:GetObject` on `fraud-models/*`.
- Quota: requests.cpu 30, requests.memory 60Gi, pods 50, LoadBalancer 0, NodePort 0.
- Custom role `team-deploy` (no `pods/exec`, no `secrets` list) for the owner group; exec via JIT.
- Image signatures: enforce.

Verification run after merge:

```bash
kubectl auth can-i create pods/exec -n fraud-scoring-prod --as=<user> --as-group=<owner-group>   # expect: no
kubectl run np-test -n fraud-scoring-prod --image=busybox:1.36 --restart=Never --rm -it -- wget -qO- -T 3 http://ledger.ledger-prod.svc:8080   # expect: timeout (denied)
```

Note: `kubectl run` with a bare busybox pod is rejected under `restricted` unless the securityContext is set; use `--overrides` with a compliant securityContext or a pre-built test pod manifest.

## Done when

- [ ] PR merged; GitOps sync healthy
- [ ] Team can deploy with the paved-path chart and cannot exec in prod without elevation
- [ ] Default deny proven with a negative test
- [ ] Workload identity proven (call succeeds) and scoped (call to another table fails)
- [ ] Namespace appears in inventory with owner, tier, data class

Controls: NIST 800-53 AC-3, AC-4, AC-6, CM-7, SC-6, SC-7. CIS Kubernetes Benchmark section 5 (policies).
