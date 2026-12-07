---
template: kubernetes-upgrade-plan
owner: <kubernetes-platform-team>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Kubernetes upgrade plan

Purpose: plan a minor version upgrade across a fleet of clusters in rings, with compatibility checks, communication and rollback options.

Use when: a new minor version becomes available on the managed service, or a cluster approaches end of standard support.

> Instructions: one plan per minor version per fleet. Control plane minor upgrades cannot be rolled back on EKS, AKS or GKE; the safety net is ring order, pre-checks and the ability to rebuild or fail over. Upgrade one minor at a time (1.32 → 1.33, not 1.32 → 1.34).

## 1. Summary

| Field | Value |
|---|---|
| From → to | |
| Platform | |
| Clusters in scope | |
| Driver | new features / end of support on <date> / CVE |
| Target completion | |
| Change record | |

## 2. What changes in this version

| Change | Type (removed API / deprecated / default changed / feature GA) | Impact on us | Action |
|---|---|---|---|

> Read the upstream changelog "Urgent upgrade notes" and the managed-service release notes. Check removed APIs with pluto or the EKS upgrade insights / AKS and GKE deprecation insights.

## 3. Compatibility checks

| Check | Command / source | Result |
|---|---|---|
| Deprecated/removed APIs in use | `kubectl get --raw /metrics \| grep apiserver_requested_deprecated_apis`; `pluto detect-all-in-cluster` | |
| Charts and manifests in git use current APIs | `pluto detect-files -d <repo>` | |
| Add-ons compatible (CNI, CSI, CoreDNS, kube-proxy, ingress, cert-manager, policy engine, GitOps, observability) | vendor compatibility matrices | |
| Admission webhooks support the new version | policy engine release notes | |
| Client tools (kubectl, Helm, Terraform provider) within skew | | |
| PDBs allow drains (no `ALLOWED DISRUPTIONS 0` on multi-replica apps) | `kubectl get pdb -A` | |
| Node pool capacity for surge | quota and subnet IPs | |

## 4. Rings

*Numbers below are suggested defaults, tune to your environment.*

| Ring | Clusters | Date | Bake time | Go criteria |
|---|---|---|---|---|
| 0 | sandbox / platform test | | 3 days | conformance smoke, add-ons healthy |
| 1 | dev / non-prod | | 1 week | no app team issues raised |
| 2 | prod low-tier | | 1 week | SLOs normal |
| 3 | prod Tier 1 | | | |

## 5. Per-cluster steps (summary)

1. Pre-checks (section 3) on that cluster.
2. Backup (Velero / managed backup) and confirm success.
3. Upgrade control plane.
4. Upgrade managed add-ons to versions for the new minor.
5. Upgrade node pools (surge settings, drain timeouts), system pool first.
6. Verify (runbook `cluster-upgrade.md`).

## 6. Security considerations

- [ ] New version's Pod Security Admission levels reviewed (`enforce-version: latest` picks up changes)
- [ ] Admission policies tested on the new version in ring 0
- [ ] Audit logging and runtime detection agents verified after upgrade
- [ ] Any security features now GA that we planned to adopt (list)
- [ ] CVEs fixed by this version noted for the risk register

## 7. Communication

| When | Audience | Message |
|---|---|---|
| T−14 days | app teams | dates per ring, removed APIs, what they must change |
| T−1 day | app teams on that ring | reminder and freeze window |
| T+0 | channel | start/finish per cluster |

## 8. Rollback and contingency

| Failure | Response |
|---|---|
| Add-on incompatible after control plane upgrade | roll add-on to compatible version; pause ring |
| Node pool upgrade breaks workloads | stop node upgrade, keep old pool, create new pool on previous node version if supported, migrate back |
| Control plane issue | open provider case; fail over traffic to another cluster/region; rebuild from IaC as last resort |

---

## Worked example (fictional)

| Field | Value |
|---|---|
| From → to | 1.32 → 1.33 |
| Platform | EKS |
| Clusters | 7 (1 sandbox, 2 non-prod, 4 prod) |
| Driver | 1.32 end of standard support approaching; avoid extended support charges |
| Target | 6 weeks |

What changes (relevant to us):
- Removed/deprecated APIs: none removed in this minor that we use (pluto clean across 41 charts). Note: Endpoints API is deprecated in favour of EndpointSlices in 1.33; our monitoring sidecar still lists Endpoints, warning only.
- Sidecar containers (native) GA in 1.33: plan to migrate log shipper sidecars later, not part of this upgrade.

Compatibility: VPC CNI, CoreDNS, kube-proxy, EBS CSI upgraded via EKS add-ons to versions listed for 1.33 by `aws eks describe-addon-versions`. Kyverno and Argo CD versions confirmed compatible from their release notes. EKS upgrade insights: all PASSING.

PDB finding: `ledger-api` PDB `minAvailable: 2` with 2 replicas blocks drains. Fixed by raising replicas to 3 before ring 2.

Rings: sandbox Week 1, non-prod Week 2, prod low-tier Week 4, prod Tier 1 Week 5 (outside month-end close).

Outcome log (filled during execution): ring 0 found one Kyverno policy using a deprecated field; fixed in policy repo v2.8.1 before ring 1.

## Done when

- [ ] All clusters on target version
- [ ] Add-ons on supported versions for the new minor
- [ ] No deprecated API calls in metrics for 7 days (or tracked)
- [ ] Security agents and audit logging verified on every cluster
- [ ] Version currency metric updated

Controls: NIST 800-53 SI-2 (flaw remediation), SA-22 (unsupported components), CM-3, CM-4, CP-10.
