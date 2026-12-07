# Runbook: admission policy blocking deploys

Purpose: unblock deployments rejected by an admission controller, by fixing the workload or narrowing the policy, without quietly turning security off.

Use when: deploys fail with `admission webhook "..." denied the request`, `violates PodSecurity`, `ValidatingAdmissionPolicy ... denied request`, or `failed calling webhook` (timeouts / connection refused).

## Trigger

- App team reports deploy rejected, or
- GitOps sync shows many apps failing at once, or
- Alert on admission webhook error rate / latency.

## Preconditions

- Platform access to policies, webhook configurations and policy engine namespace.
- The exact error text from the failed apply/sync.

## Step 0: which of three problems is it?

| Error text contains | Problem | Go to |
|---|---|---|
| `denied the request` + rule/policy name | Policy working as designed; workload violates it | Step 1 |
| `violates PodSecurity "restricted:latest"` (or baseline) | Pod Security Admission (built-in) | Step 2 |
| `failed calling webhook`, `context deadline exceeded`, `connection refused`, `no endpoints available` | Policy engine down or unreachable | Step 3 |
| Started right after a policy change | New/changed policy too broad | Step 4 |

## Step 1: workload violates a policy

1. Read the message; it names the policy and rule.
2. Reproduce without changing anything:

```bash
kubectl apply --dry-run=server -f <manifest>.yaml
helm template <release> <chart> -f values.yaml | kubectl apply --dry-run=server -f -
```

3. Look up the rule:

```bash
kubectl get clusterpolicies,policies -A                       # Kyverno
kubectl get policyreports -n <ns> -o wide                     # Kyverno/PSA-style reports per namespace
kubectl get constraints                                       # Gatekeeper (all constraint kinds)
kubectl get validatingadmissionpolicies,validatingadmissionpolicybindings
```

4. Fix the workload (preferred). Common fixes:

| Violation | Fix in manifest |
|---|---|
| Unsigned image / wrong signer | build through the release pipeline that signs; use digest |
| Registry not allowed | mirror image into approved registry |
| `latest` tag | pin a version and digest |
| Missing labels | add `owner`, `app` |
| Runs as root / privilege escalation | `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, drop ALL capabilities |
| LoadBalancer service not allowed | use the shared gateway/ingress |

5. If the fix cannot ship in time and the risk is accepted: create a scoped, expiring exception (Kyverno `PolicyException` for named resources in one namespace; Gatekeeper `excludedNamespaces` on that constraint or a label-based match; VAP binding `matchResources` exclusion). Record risk owner and expiry. Never exempt a whole cluster.

## Step 2: Pod Security Admission

```bash
kubectl get ns <ns> --show-labels | tr ',' '\n' | grep pod-security
kubectl label --dry-run=server --overwrite ns <ns> pod-security.kubernetes.io/enforce=<level>   # shows which existing pods would violate
```

Fix the securityContext. Required for `restricted`: `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]` (only `NET_BIND_SERVICE` may be added), `seccompProfile.type: RuntimeDefault` (or Localhost), no host namespaces, no hostPath, volume types limited.

Lowering a namespace's enforce level is an exception (Step 1.5 rules apply) and needs Security approval for Tier 1.

## Step 3: policy engine down (fail-closed outage)

With `failurePolicy: Fail`, a dead webhook blocks every matching request, sometimes including the policy engine's own recovery.

```bash
kubectl get validatingwebhookconfigurations,mutatingwebhookconfigurations -o custom-columns=NAME:.metadata.name,FAIL:.webhooks[*].failurePolicy,TIMEOUT:.webhooks[*].timeoutSeconds
kubectl get pods -n <policy-engine-ns> -o wide
kubectl get endpointslices -n <policy-engine-ns>
kubectl logs -n <policy-engine-ns> deploy/<engine-deployment> --tail=100
kubectl get events -n <policy-engine-ns> --sort-by=.lastTimestamp | tail
```

Restore the engine first: scale replicas, fix resource limits (OOMKilled), fix NetworkPolicy blocking API server → webhook traffic, fix its certificate.

If the engine cannot start because its own pods are blocked by the webhook: the webhook config should exclude the engine's namespace and `kube-system` (baseline item AD-8). If it does not:

```bash
kubectl get validatingwebhookconfiguration <name> -o yaml > webhook-backup.yaml     # keep a copy
kubectl patch validatingwebhookconfiguration <name> --type=json -p '[{"op":"replace","path":"/webhooks/0/failurePolicy","value":"Ignore"}]' --dry-run=server
kubectl patch validatingwebhookconfiguration <name> --type=json -p '[{"op":"replace","path":"/webhooks/0/failurePolicy","value":"Ignore"}]'   # ⚠️ security gap: policies not enforced while Ignore
```

Notes:
- Kyverno and Gatekeeper manage their own webhook configurations and may revert manual patches; prefer changing the engine's Helm values (failure policy, namespace exclusions) through GitOps.
- While `Ignore` is set, anything can be admitted. Announce it, keep the window short, and afterwards scan for workloads admitted during the window:

```bash
kubectl get pods -A -o json | jq -r --arg t "<window-start-iso>" '.items[] | select(.metadata.creationTimestamp > $t) | "\(.metadata.namespace)\t\(.metadata.name)"'
```

## Step 4: a new policy is too broad

- Switch the new rule to audit mode (Kyverno `validationFailureAction: Audit` / `failureAction: Audit` per rule in newer versions; Gatekeeper `enforcementAction: dryrun` or `warn`; VAP binding `validationActions: [Warn, Audit]`) through GitOps.
- Use the policy report to see how many workloads violate it, notify owners, set an enforce date.

## Verification

- [ ] Blocked deploys succeed (or fail only on real violations with clear owners)
- [ ] Webhooks back to `failurePolicy: Fail` where that is the standard
- [ ] Exceptions recorded with expiry
- [ ] Workloads admitted during any `Ignore` window reviewed

## Rollback

Revert the policy PR (GitOps). Restore webhook config from `webhook-backup.yaml` if you patched it.

## Evidence to keep

- Error messages, policy names, exception records
- Timestamps of any fail-open window and the review of what was admitted

Controls: NIST 800-53 CM-7, CM-6, CM-14, SI-7, AC-6, CA-7. Policy exceptions map to risk acceptance (RA-7 response to findings, PM-9 risk strategy).
