---
template: cloud-change-request
owner: <change-author>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Cloud change request

Purpose: describe an infrastructure change so a reviewer can judge risk, blast radius and rollback in under five minutes.

Use when: any change to shared or production cloud infrastructure that is not a pre-approved standard change (standard changes have their own runbook).

> Instructions: attach the plan output (`terraform plan`, `az deployment what-if`, or equivalent). If you cannot produce a dry-run for this change, say why in section 4. Classify honestly: under-classifying to dodge review is the most common cause of change-related incidents.

## 1. Summary

| Field | Value |
|---|---|
| Title | |
| Author (role) | |
| PR / pipeline link | |
| Change type | standard / normal / emergency |
| Planned window (UTC) | |
| Environments | |

## 2. What and why

What changes (resources, counts from plan: add / change / destroy):

Why now:

## 3. Risk

| Question | Answer |
|---|---|
| Blast radius (which workloads/users if it goes wrong) | |
| Does it touch Identity (roles, policies, CA, trust)? | yes/no |
| Does it touch Network paths (routes, firewall, NSG/SG, DNS)? | yes/no |
| Does it delete or replace any stateful resource? | yes/no; if yes, backup confirmed: |
| Does it weaken a guardrail or add an exception? | yes/no; if yes, security approval: |
| Risk rating | low / medium / high |

## 4. Dry run

```text
<paste plan / what-if summary: Plan: X to add, Y to change, Z to destroy>
```

## 5. Steps

1.
2.

## 6. Verification

| Check | Command / dashboard | Expected |
|---|---|---|

## 7. Rollback

| Trigger | Steps | Time to roll back |
|---|---|---|

## 8. Approvals

| Role | Required when | Decision |
|---|---|---|
| Peer reviewer | always | |
| Service owner | blast radius includes their service | |
| Security engineering | Identity changes, guardrail weakening, new Internet exposure | |
| CAB | high risk or outside window | |

---

## Worked example (fictional)

| Field | Value |
|---|---|
| Title | Move spoke `vnet-orders-prod` egress from NAT gateway to hub firewall |
| Change type | normal |
| Window | Tue 02:00 to 03:00 UTC |
| Environments | prod |

What: add UDR `0.0.0.0/0 → 10.64.0.4` on 3 subnets, disassociate NAT gateway, add 6 FQDN rules to firewall policy. Plan: 4 to add, 3 to change, 0 to destroy.

Why: spoke egress currently bypasses inspection (finding SEC-2291, High).

| Risk question | Answer |
|---|---|
| Blast radius | order-api outbound calls (payment provider, email service) |
| Identity | no |
| Network | yes |
| Stateful deletes | no |
| Guardrail weakening | no (strengthens) |
| Risk | medium |

Verification:
- `az network nic show-effective-route-table -g rg-orders-prod -n <nic> -o table` shows 0.0.0.0/0 next hop VirtualAppliance 10.64.0.4.
- Synthetic transaction "checkout" green for 15 min.
- Firewall logs show allowed hits to `api.<payment-provider>` and zero denies from 10.65.12.0/24 for listed FQDNs.

Rollback: revert PR, apply (re-associates NAT gateway, removes UDR). Tested in nonprod: 4 minutes.

Payment provider allow-list updated with firewall public IP two days before (ticket attached).

## Done when

- [ ] Plan attached and matches the PR head commit
- [ ] Rollback tested in a lower environment or explained
- [ ] Required approvals recorded
- [ ] Verification evidence attached after the change
- [ ] Change closed with outcome: success / rolled back / partial

Controls: NIST 800-53 CM-3, CM-4 (impact analysis), CM-5, SA-10.
