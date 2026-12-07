# Kubernetes Platform Engineer: handbook

Purpose: what a Kubernetes platform engineer owns (clusters as a product for internal teams), how the work is paced and measured, and the security duties that come with running shared multi-tenant compute.

Use when: starting in the role, building a platform team, or deciding who owns a NetworkPolicy, an admission policy, a cluster upgrade or a compromised pod.

---

## 1. What the role owns

The platform engineer runs the clusters (EKS, AKS, GKE, or self-managed) and everything that makes them usable and safe for application teams: cluster lifecycle and upgrades, node pools, networking (CNI, ingress, service mesh), RBAC and tenancy, admission policy, add-ons (cert-manager, external-dns, GitOps controller, observability agents), backup and restore, and the paved path for deploying.

A cluster is a shared kernel and a shared control plane. One team's privileged pod is every team's problem. The platform team sets the guardrails so that the easiest way to deploy is also the safe one.

| Owns outright | Shares | Does not own (must not break) |
|---|---|---|
| Cluster lifecycle, versions, node images | Cloud networking (with Cloud Eng) | App manifests and Helm values (app teams) |
| Pod Security, NetworkPolicy defaults, admission policies | Image signing (with DevOps) | App SLOs (SRE/app teams) |
| Namespace / tenant onboarding, RBAC model | Runtime detection (with SOC) | Detection rules content |
| Cluster add-ons and their upgrades | Incident response (with SOC, SRE) | Cloud account guardrails |
| Cluster backup/restore (Velero, etcd snapshots) | Capacity (with SRE, FinOps) | |
| GitOps controllers and platform repos | | |

---

## 2. Zone-by-zone responsibilities

### Identity

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Human access to clusters | SSO via cloud IAM (EKS access entries, AKS Entra ID integration, GKE IAM/Google Groups for RBAC); no shared kubeconfigs | Read-only by default, JIT elevation for write in prod; `cluster-admin` bound only to break-glass group | AC-2, AC-6 |
| Local accounts | Disabled where supported (AKS `--disable-local-accounts`); static token files not used | Client certificate auth not used for humans | IA-2, IA-5 |
| RBAC | Namespace-scoped Roles for teams; no wildcard verbs/resources | RBAC as code; quarterly review of ClusterRoleBindings; alerts on new cluster-admin bindings | AC-6(1), AC-6(7) |
| Workload identity | EKS Pod Identity / IRSA, AKS Workload Identity, GKE Workload Identity Federation; no node-role inheritance for app credentials | Node roles minimal; IMDS blocked from pods (hop limit 1 on EKS nodes, metadata concealment) | IA-9, AC-6 |
| Service account tokens | `automountServiceAccountToken: false` by default | Bound, short-lived projected tokens only | IA-5, AC-6 |

### Network

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| API server exposure | Private endpoint, or public with authorised IP ranges | Private only; access via bastion/VPN/Connect Gateway | SC-7, AC-17 |
| NetworkPolicy | Default deny ingress per namespace; CNI that enforces policy | Default deny egress too, with explicit allow to DNS and needed services; FQDN egress policies where CNI supports | SC-7, AC-4 |
| Ingress | One managed ingress/gateway class, TLS everywhere, WAF in front for public | Gateway API, mTLS between services (mesh) for sensitive tenants | SC-8, SC-7 |
| Pod-to-cloud metadata | Blocked unless needed | Enforced by NetworkPolicy and node config | SC-7 |

### Data

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Secrets at rest | etcd encryption with KMS (EKS envelope encryption, AKS KMS etcd encryption, GKE application-layer secrets encryption) | Secrets pulled from external store (CSI driver / External Secrets) so Kubernetes Secrets are not the source of truth | SC-28, SC-12 |
| Persistent volumes | Encrypted storage classes only | CMK-backed classes for confidential data; snapshot policy | SC-28, CP-9 |
| Backup | Velero (or managed backup: AKS Backup, Backup for GKE) for namespaces and PVs | Restore tested quarterly into a clean cluster | CP-9, CP-10 |

### Workload

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Pod Security | Pod Security Admission `baseline` enforced on all app namespaces, `restricted` warn | `restricted` enforced; exceptions via labelled namespaces with expiry | CM-7, AC-6 |
| Resource governance | ResourceQuota and LimitRange per namespace | Priority classes; PodDisruptionBudgets required for Tier 1 | SC-5, SC-6 |
| Images | Allowed registries only | Signed images verified at admission; digest pinning | SI-7, CM-14 |
| Nodes | Managed node images, auto-upgrade channel or monthly rotation | Minimal OS (Bottlerocket, Azure Linux, Container-Optimized OS), no SSH, read-only root | CM-2, SI-2 |

### Detection & Response

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Audit logs | API server audit logs enabled and shipped to SIEM | Alerts: exec into pods in prod, new ClusterRoleBinding, secrets list/get by humans, privileged pod created, admission webhook changed | AU-2, AU-6, AU-12 |
| Runtime detection | Defender for Containers / GuardDuty EKS Runtime Monitoring / GKE threat detection, or Falco/Tetragon | Detections tuned per tenant; response playbooks for compromised pod | SI-4, IR-4 |
| Forensics readiness | Can isolate a pod and capture its state | Practised quarterly (`runbooks/compromised-pod.md`) | IR-4, AU-9 |

### Governance

*Numbers below are suggested defaults, tune to your environment.*

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Benchmarks | CIS Kubernetes / managed (EKS, AKS, GKE) benchmark scanned (kube-bench where applicable) | Score tracked per cluster; exceptions with expiry | CA-7, CM-6 |
| Version support | No cluster on an out-of-support minor version | Upgrade within 3 months of a new minor version becoming available on the managed service | SI-2, SA-22 |
| Policy as code | Admission policies in git, tested | Policy library with tests, reports per namespace for owners | CM-6, CM-7 |

### Delivery

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Deploy path | GitOps (Argo CD/Flux) or pipeline with scoped deploy identity | GitOps only for prod; no human `kubectl apply` in prod | CM-3, CM-5 |
| Platform changes | Cluster config and add-ons in IaC/GitOps | Canary clusters; changes roll ring by ring | CM-3, CM-4 |
| Helm charts | Pinned chart versions from trusted repos | Internal chart mirror, charts scanned | SR-3, SR-4 |

### AI Systems

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| GPU node pools | Separate node pools with taints; quotas per namespace | Device plugin and driver versions managed like node images; GPU cost per tenant reported | SC-6, CM-2 |
| Model serving | Model servers run under the same Pod Security and NetworkPolicy rules | Model artifacts pulled from signed registry; egress denied by default (prompted agents cannot reach the Internet unless allowed) | SI-7, SC-7 |

---

## 3. Cadence calendar

| When | What | Output |
|---|---|---|
| Daily | Cluster health (nodes NotReady, failing system pods, pending pods); runtime detection alerts | Tickets/incidents |
| Daily | Review admission policy denies with spikes (teams blocked?) | Help or exception decisions |
| Weekly | Node image / add-on CVE review; GitOps sync failures; certificate expiry (cert-manager) | Patch PRs |
| Weekly | New ClusterRoleBindings and privileged namespaces review | Approved or reverted |
| Monthly | Node pool rotation (if not auto-upgraded); RBAC review for prod; quota vs usage per tenant | Rotation done, review record |
| Monthly | Restore test of one namespace (Velero/managed backup) | Evidence |
| Quarterly | Minor version upgrade per cluster ring; CIS benchmark rescan; compromised-pod drill | Upgrade records, score, drill report |
| Quarterly | Admission policy library review: tighten one rule from audit to enforce | Policy PR |
| Annual | Full cluster rebuild from code in a new account/project (proves IaC completeness); platform roadmap | Rebuild report |

---

## 4. First 30 / 60 / 90 days

**Days 1 to 30**
- Inventory clusters: version, support end date, node images, CNI, add-ons with versions, public/private API endpoint.
- Who has `cluster-admin`? (`kubectl get clusterrolebindings -o json | jq` query in cheatsheet).
- Pod Security labels per namespace; privileged pods running; namespaces without NetworkPolicy.
- Is the API server audit log enabled and reaching the SIEM?

**Days 31 to 60**
- Publish the cluster hardening baseline (`templates/cluster-hardening-baseline.md`).
- PSA `baseline` enforce on all app namespaces; `restricted` in warn/audit.
- Default-deny NetworkPolicy in new namespaces via onboarding template.
- Plan upgrades for any cluster within 90 days of end of support.

**Days 61 to 90**
- Admission policy for signed images in audit mode; allowed registries enforced.
- Namespace onboarding self-service through a PR.
- Run first compromised-pod drill and first restore test.
- Report metrics in section 5.

---

## 5. How the role is measured

*Numbers below are suggested defaults, tune to your environment.*

| Metric | Formula | Target range | Notes |
|---|---|---|---|
| Version currency | clusters on a supported minor version / clusters | 100%; ≤ 1 minor behind latest available on managed service | Track days to end of support |
| Pod Security coverage | app namespaces with PSA enforce ≥ baseline / app namespaces | 100% baseline; ≥ 80% restricted | System namespaces tracked separately |
| NetworkPolicy coverage | namespaces with default-deny ingress / app namespaces | 100%; egress default deny ≥ 60% | |
| Privileged workloads | pods with privileged, hostPID, hostNetwork or hostPath outside approved system namespaces | 0 | |
| Signed image enforcement | prod namespaces with signature verification enforced / prod namespaces | 100% for Tier 1 | |
| cluster-admin holders | human principals bound to cluster-admin (excluding break-glass) | 0 standing | |
| Upgrade lead time | days from managed minor GA to all prod clusters upgraded | ≤ 90 days | |
| Platform availability | API server + ingress SLO attainment | ≥ 99.9% (per platform SLO) | |
| Restore test success | successful restores within RTO / tests | 100% | |
| Tenant onboarding time | median(namespace ready − request) | ≤ 1 business day | Self-service target: minutes |

---

## 6. RACI with neighbouring roles

| Activity | K8s Platform | Cloud Eng | DevOps | SRE | Security Eng / SOC | App team |
|---|---|---|---|---|---|---|
| Cluster provisioning and upgrades | A/R | C | I | C | C | I |
| VPC/VNet, subnets, IP plan for clusters | C | A/R | I | I | C | I |
| Cluster hardening baseline | R | C | I | I | A | I |
| Admission policies | A/R | I | C | I | C | C |
| Image signing in pipeline | C | I | A/R | I | C | I |
| Namespace onboarding | A/R | I | I | I | I | R (request) |
| App manifests / Helm values | C | I | C | C | C | A/R |
| Runtime detection rules | C | I | I | I | A/R | I |
| Compromised pod response | R | C | I | C | A | C |
| Cluster backup and restore | A/R | C | I | C | I | C |
| Platform SLO and on-call | R | I | I | A | I | I |
| Workload identity setup | R | R | C | I | C | C |

---

## 7. Failure modes

| Failure mode | Early signal | Fix |
|---|---|---|
| Everyone is cluster-admin | dozens of human ClusterRoleBindings | Namespace roles, JIT elevation, alert on new bindings |
| Upgrade debt | clusters 3+ minors behind, extended support fees | Upgrade rings, quarterly cadence, deprecated API checks in CI |
| Flat pod network | no NetworkPolicies; any pod reaches any DB | Default deny via onboarding; policy coverage metric |
| Privileged "just for now" | hostPath and privileged pods in app namespaces | PSA enforce; exceptions expire |
| Admission webhook outage blocks everything | failurePolicy Fail with single-replica webhook | HA webhook, PDB, scoped namespaceSelector excluding kube-system, runbook |
| Node role abuse | apps use node IAM role for cloud access | Workload identity, IMDS restrictions |
| Backup that cannot restore | Velero backups "Completed" but never restored | Monthly restore test |
| Snowflake clusters | manual changes, clusters differ | Everything via IaC/GitOps; annual rebuild |

---

## 8. What good looks like

| Level | Scope | Security signal | Ready for next level when |
|---|---|---|---|
| Junior | Onboards namespaces, handles node issues, follows upgrade runbook | Refuses to grant cluster-admin to unblock someone; reads audit logs | Runs a minor upgrade on a non-prod cluster end to end |
| Mid | Owns a cluster ring or an area (networking, policy, add-ons) | Writes admission policies with tests; designs tenant isolation | Leads a prod upgrade and a compromised-pod drill |
| Senior | Owns platform architecture, multi-cluster strategy, standards | Threat-models the platform (container escape, SSRF to metadata, supply chain); sets enforcement roadmap | Teams choose the platform's paved path because it is easiest |

Interview signals:
- Explains what Pod Security `restricted` blocks and why `hostPath` is dangerous.
- Can describe how a pod gets cloud credentials on their platform of choice without node roles.
- Knows the risk of `failurePolicy: Fail` on webhooks and how to scope it.
- Has a real upgrade story with a deprecated API that bit them.

---

## 9. Files in this folder

- `cheatsheet.md`
- `templates/cluster-hardening-baseline.md`
- `templates/namespace-onboarding.md`
- `templates/upgrade-plan.md`
- `runbooks/compromised-pod.md`
- `runbooks/node-notready.md`
- `runbooks/cluster-upgrade.md`
- `runbooks/admission-policy-blocking-deploys.md`
- `runbooks/etcd-backup-restore.md`

References: [Kubernetes security docs](https://kubernetes.io/docs/concepts/security/), [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/), [CIS Kubernetes Benchmark](https://www.cisecurity.org/benchmark/kubernetes), [NSA/CISA Kubernetes Hardening Guide](https://media.defense.gov/2022/Aug/29/2003066362/-1/-1/0/CTR_KUBERNETES_HARDENING_GUIDANCE_1.2_20220829.PDF), [Sigstore policy-controller](https://docs.sigstore.dev/policy-controller/overview/), [Kyverno](https://kyverno.io/docs/).
