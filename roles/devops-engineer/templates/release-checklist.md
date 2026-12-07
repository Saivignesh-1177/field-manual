---
template: release-checklist
owner: <release-owner-role>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Release checklist

Purpose: a short, repeatable gate for a production release that covers integrity, security, rollback and communication.

Use when: shipping a release to production that is not a fully automated continuous deploy, or when a continuous-deploy service ships a high-risk change (schema migration, auth change, new external exposure).

> Instructions: copy per release into the release issue/PR. Tick only what you checked; "n/a" needs a reason. Keep it under 15 minutes to complete; if it takes longer, automate the slow item.

## 1. Release facts

| Field | Value |
|---|---|
| Service | |
| Version / tag | |
| Commit SHA | |
| Artifact digest | `sha256:` |
| Previous version (rollback target) | |
| Release owner (role) | |
| Window | |
| Risk | low / medium / high |

## 2. Before deploy

**Integrity**
- [ ] Tag is signed and points to the commit that passed CI
- [ ] Artifact digest matches the one tested in staging (promotion record linked)
- [ ] Signature and provenance verify (`cosign verify` / `gh attestation verify`)
- [ ] SBOM attached to the release

**Security**
- [ ] No open Critical vulnerabilities with a fix; Highs triaged
- [ ] New external endpoints, auth changes or permission changes reviewed by AppSec
- [ ] New secrets/config exist in prod secret store (names checked, values not shared in chat)
- [ ] Feature flags for risky paths default to off

**Change content**
- [ ] Changelog generated from PRs, reviewed for surprises
- [ ] DB migrations are backward compatible with the previous version (expand/contract)
- [ ] Downstream/upstream teams notified for contract changes

**Operability**
- [ ] Dashboards and alerts for new features exist
- [ ] Rollback steps written below and tested in staging for this release type
- [ ] On-call aware; not during a freeze

## 3. Deploy

- [ ] Deploy through the pipeline only (record run URL)
- [ ] Canary / first wave healthy for the agreed bake time (error rate, latency, saturation)
- [ ] Full rollout

## 4. After deploy

- [ ] SLO burn rate normal for 1 hour
- [ ] Synthetic checks green
- [ ] Error logs: no new error signature
- [ ] Release notes published; ticket closed with outcome

## 5. Rollback plan

| Trigger | Action | Owner |
|---|---|---|
| Error rate > <x>% for 5 min or burn rate alert | redeploy previous digest via pipeline | release owner |
| Migration failure | stop, run down-migration only if tested; otherwise fix forward | |

---

## Worked example (fictional)

| Field | Value |
|---|---|
| Service | ledger-api |
| Version | v4.18.0 |
| Commit | `9f2c1e7` |
| Digest | `sha256:4be1...a90c` |
| Rollback target | v4.17.3 (`sha256:77d0...1e2f`) |
| Risk | medium (new column + new endpoint `/v1/adjustments`) |

Notes:
- Migration adds nullable column `adjustment_reason`; v4.17.3 ignores it, so rollback is safe without a down-migration.
- `/v1/adjustments` requires scope `ledger.adjust`; AppSec reviewed the authz check (PR #812). Endpoint behind flag `adjustments_enabled=false` until finance sign-off.
- Canary 10% for 20 min: 5xx 0.04% (baseline 0.05%), p95 182 ms (baseline 176 ms). Promoted.
- Outcome: success. Flag enabled two days later after sign-off.

## Done when

- [ ] Every box ticked or marked n/a with reason
- [ ] Run URL, digest and outcome recorded in the release issue
- [ ] Any skipped check has a follow-up ticket

Controls: NIST 800-53 CM-3, CM-4, SA-10, SI-7, CP-10. DORA change failure rate depends on recording release outcome here.
