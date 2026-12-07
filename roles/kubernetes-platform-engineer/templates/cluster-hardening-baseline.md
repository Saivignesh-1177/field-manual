---
template: cluster-hardening-baseline
owner: <kubernetes-platform-team> with <security-engineering>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Cluster hardening baseline

Purpose: the minimum security configuration every Kubernetes cluster must have, covering control plane, nodes, identity, Pod Security, NetworkPolicy, RBAC, admission policy and image signing, with how to check each item.

Use when: building a new cluster, assessing an existing one, or reviewing a platform change.

> Instructions: one copy per cluster (or per cluster class if built from one module). Fill the Status column with pass / fail / exception, and link evidence. Items marked "B" are blocking for production. Managed-service equivalents are listed; pick your platform's column.

## 1. Cluster

| Field | Value |
|---|---|
| Cluster | |
| Platform | EKS / AKS / GKE / other |
| Version | |
| Environment | |
| Tenancy | single team / multi-team / multi-tenant untrusted |
| Built from (IaC module + version) | |

## 2. Control plane and API access

| # | Control | B | EKS | AKS | GKE | Status |
|---|---|---|---|---|---|---|
| CP-1 | API endpoint private or IP-restricted | B | private endpoint / `publicAccessCidrs` | private cluster / `--api-server-authorized-ip-ranges` | private endpoint / authorised networks | |
| CP-2 | Audit logs on and shipped to SIEM | B | control plane logging `audit` | diagnostic setting `kube-audit-admin` | Cloud Audit Logs (on by default) + sink | |
| CP-3 | Secrets encrypted with KMS | B | envelope encryption with KMS key | KMS etcd encryption | application-layer secrets encryption | |
| CP-4 | Supported minor version, within support window | B | | | | |
| CP-5 | Local/static auth disabled | B | access entries / IAM only, no static tokens | `--disable-local-accounts` + Entra ID | no basic auth / client certs | |

## 3. Identity and RBAC

| # | Control | B | Check | Status |
|---|---|---|---|---|
| ID-1 | No standing human `cluster-admin` except break-glass group | B | cheatsheet §3 cluster-admin query | |
| ID-2 | Team access via groups bound to namespace Roles | B | `kubectl get rolebindings -A` | |
| ID-3 | No wildcard (`*`) verbs/resources in custom roles | | cheatsheet wildcard query | |
| ID-4 | Sensitive verbs restricted: `escalate`, `bind`, `impersonate`, `pods/exec`, `secrets` get/list, `nodes/proxy` | B | `kubectl auth can-i` per group | |
| ID-5 | Workload identity for cloud access (EKS Pod Identity / IRSA, AKS Workload Identity, GKE Workload Identity Federation) | B | no cloud keys in Secrets | |
| ID-6 | Pods cannot reach node IMDS credentials (EKS IMDSv2 hop limit 1, GKE metadata server, AKS NetworkPolicy to 169.254.169.254) | B | test from a pod | |
| ID-7 | Default ServiceAccount: `automountServiceAccountToken: false` | | patch per namespace at onboarding | |

## 4. Pod Security

| # | Control | B | Check | Status |
|---|---|---|---|---|
| PS-1 | PSA `enforce=baseline` on every app namespace | B | `kubectl get ns -L pod-security.kubernetes.io/enforce` | |
| PS-2 | PSA `warn=restricted`, `audit=restricted` on every app namespace | | same | |
| PS-3 | `enforce=restricted` on Tier 1 / internet-facing namespaces | | same | |
| PS-4 | `privileged` level only on listed system namespaces | B | same | |
| PS-5 | ResourceQuota and LimitRange in every app namespace | | `kubectl get quota,limitrange -A` | |

## 5. Network

| # | Control | B | Check | Status |
|---|---|---|---|---|
| NW-1 | CNI enforces NetworkPolicy (Calico, Cilium, Azure NPM/Cilium, GKE Dataplane V2, VPC CNI network policy) | B | policy test pod | |
| NW-2 | Default-deny ingress in every app namespace | B | cheatsheet namespaces-without-policy | |
| NW-3 | Default-deny egress with explicit allows (DNS, required services) | | | |
| NW-4 | Ingress/Gateway TLS only; public ingress behind WAF | B | | |
| NW-5 | Nodes have no public IPs | B | cloud CLI | |

## 6. Admission policy

> Use one engine: Kyverno, OPA Gatekeeper, or in-tree ValidatingAdmissionPolicy (CEL). Run new rules in audit first, then enforce.

| # | Rule | B | Mode now | Status |
|---|---|---|---|---|
| AD-1 | Images only from allowed registries | B | | |
| AD-2 | Image referenced by digest (prod) | | | |
| AD-3 | Image signature verified (Sigstore policy-controller, Kyverno `verifyImages`, Ratify with Gatekeeper, or cloud-native e.g. GKE Binary Authorization) | B (Tier 1) | | |
| AD-4 | No `latest` tag | | | |
| AD-5 | Required labels (owner, app) | | | |
| AD-6 | No `hostPath`, `hostNetwork`, `hostPID` outside system namespaces (backs up PSA) | | | |
| AD-7 | Services of type LoadBalancer / NodePort only in approved namespaces | | | |
| AD-8 | Webhook HA: ≥ 2 replicas, PDB, `kube-system` and the policy engine namespace excluded | B | | |

## 7. Nodes

| # | Control | B | Status |
|---|---|---|---|
| ND-1 | Managed, minimal OS image; auto-upgrade or monthly rotation | B | |
| ND-2 | No SSH access (SSM/IAP/`kubectl debug node` only) | | |
| ND-3 | Node IAM role minimal (registry pull, CNI, logging only) | B | |
| ND-4 | Separate node pools for system, general, sensitive/GPU workloads with taints | | |
| ND-5 | Encrypted node disks | B | |

## 8. Detection, backup, supply chain

| # | Control | B | Status |
|---|---|---|---|
| DR-1 | Runtime threat detection enabled (GuardDuty EKS Runtime Monitoring / Defender for Containers / GKE threat detection / Falco / Tetragon) | B | |
| DR-2 | Alerts: new cluster-admin binding, exec into prod pods, privileged pod, webhook config change | B | |
| DR-3 | Velero or managed backup; restore tested in last quarter | B | |
| DR-4 | GitOps for prod; human write access to prod namespaces via break-glass only | | |
| DR-5 | Add-ons pinned to versions from trusted repos; tracked for CVEs | | |

## 9. Benchmark

| Benchmark | Tool | Score | Date |
|---|---|---|---|
| CIS Kubernetes / CIS EKS / CIS AKS / CIS GKE | kube-bench (node checks), cloud posture tool | | |

---

## Worked example (fictional)

Cluster `aks-shared-prod-weu`, AKS 1.33, multi-team (9 namespaces), built from `terraform-azurerm-aks` v3.2.0.

| # | Status | Note |
|---|---|---|
| CP-1 | pass | private cluster; access via jump host in hub and `az aks command invoke` |
| CP-2 | pass | `kube-audit-admin` to Log Analytics, Sentinel analytics rules for DR-2 |
| CP-3 | pass | KMS etcd encryption with key in `kv-aks-prod` (private) |
| CP-5 | pass | `--disable-local-accounts`, Entra ID with Azure RBAC for Kubernetes |
| ID-1 | fail → fixed | 4 engineers held `Azure Kubernetes Service RBAC Cluster Admin`; replaced with PIM-eligible group, 2h max |
| ID-6 | pass | NetworkPolicy blocks 169.254.169.254 except for `azure-workload-identity` system pods |
| PS-1 | pass | all 9 app namespaces `enforce=baseline` |
| PS-3 | partial | 3 of 5 Tier 1 namespaces at `restricted`; `payments-gateway` needs `NET_BIND_SERVICE` removed (port change to 8443), exception until <yyyy-mm-dd> |
| NW-2 | pass | |
| NW-3 | partial | 6 of 9 namespaces default-deny egress |
| AD-3 | audit | Kyverno `verifyImages` in audit; 2% of images unsigned (third-party sidecar). Mirror and sign before enforce |
| AD-8 | pass | Kyverno admission controller 3 replicas, PDB minAvailable 2, excluded namespaces `kube-system`, `kyverno` |
| DR-1 | pass | Defender for Containers sensor |
| DR-3 | pass | AKS Backup; namespace restore test 2026-11-20, 14 min |

## Done when

- [ ] All "B" rows pass or have an exception with expiry and risk owner
- [ ] Evidence linked per row (command output, policy file, screenshot of setting)
- [ ] Benchmark score recorded
- [ ] Next review date set (quarterly)

Controls: NIST 800-53 AC-2, AC-6, AU-2, AU-12, CM-6, CM-7, CM-14, IA-5, SC-7, SC-28, SI-4, SI-7, CP-9. CIS Kubernetes Benchmark and managed-service CIS benchmarks. NSA/CISA Kubernetes Hardening Guidance v1.2.
