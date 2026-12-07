---
template: network-design-record
owner: <cloud-network-owner>
version: 1.0
review_date: <yyyy-mm-dd>
---

# Network design record (hub-spoke, CIDR plan)

Purpose: one record per cloud network estate (or per region) that states the topology, the IP plan, traffic rules and the reasons behind them.

Use when: building a new region or landing zone, adding a spoke, changing egress/ingress paths, or answering "can X talk to Y".

> Instructions: keep this file in the network IaC repo next to the code. Any PR that changes a CIDR, route table, firewall policy or peering must update this file in the same PR. Diagrams as code (Mermaid) so they diff.

## 1. Scope

| Field | Value |
|---|---|
| Cloud(s) and regions | |
| Hub type | Azure hub VNet / Virtual WAN, AWS Transit Gateway + inspection VPC, GCP hub VPC with NCC or Shared VPC |
| On-prem connectivity | ExpressRoute / Direct Connect / Interconnect / VPN, bandwidth, redundancy |
| Related records | ADRs, previous version |

## 2. Address plan

> Rules: no overlap with on-prem, other clouds, partner networks or each other. Reserve space for growth (plan ×2). Record every allocation here or in IPAM and link it.

| Block | Purpose | Region | Allocated to | Status |
|---|---|---|---|---|
| | Supernet for this cloud/region | | | reserved |
| | Hub | | | in use |
| | Spoke pool prod | | | in use |
| | Spoke pool non-prod | | | in use |
| | Future / DR region | | | reserved |

Subnet pattern per spoke (adjust sizes):

| Subnet | Size | Purpose | Route table | NSG / SG / firewall tag |
|---|---|---|---|---|
| snet-app | /25 | app tier | rt-spoke-default | |
| snet-data | /26 | databases, private endpoints | rt-spoke-default | |
| snet-pe | /27 | private endpoints | rt-spoke-default | |

## 3. Traffic flows

| Flow | Path | Inspected by | Allowed? | Control |
|---|---|---|---|---|
| Internet → app | WAF / ALB / Front Door / Cloud Load Balancing → spoke | WAF | yes, 443 only | SC-7 |
| Spoke → Internet | spoke → hub firewall / NAT → Internet | hub firewall, FQDN allow-list | yes, listed FQDNs | SC-7(5) |
| Spoke ↔ spoke | via hub only | hub firewall | deny by default, allow by rule | AC-4 |
| Spoke → on-prem | via hub gateway | hub firewall | listed ranges/ports | SC-7 |
| Spoke → PaaS | private endpoint in snet-pe | NSG | yes | SC-7(4) |
| Admin → VM | Bastion / SSM / IAP | session logging | yes | AC-17 |

## 4. DNS

| Item | Decision |
|---|---|
| Private zones | where they live, who links them |
| Resolver | Azure DNS Private Resolver / Route 53 Resolver endpoints / Cloud DNS forwarding |
| On-prem conditional forwarders | |
| DNS logging | Resolver query logs to central workspace |

## 5. Security controls

- [ ] Default deny between spokes
- [ ] Central egress, no direct Internet routes (0.0.0.0/0 → firewall)
- [ ] Flow logs on every VNet/VPC, central destination, retention ≥ 90 days
- [ ] No public IPs outside the ingress subnet (enforced by policy)
- [ ] PaaS public network access disabled where a private endpoint exists
- [ ] DDoS protection decision recorded (Azure DDoS Network Protection / AWS Shield Advanced / Cloud Armor)

## 6. Diagram

```mermaid
flowchart LR
  Internet --> WAF --> HubFW[Hub firewall]
  HubFW --> SpokeA[Spoke A]
  HubFW --> SpokeB[Spoke B]
  HubFW <--> OnPrem[On-prem via gateway]
  SpokeA -. private endpoint .-> PaaS[(PaaS)]
```

## 7. Decisions and trade-offs

| Decision | Options considered | Chosen | Why |
|---|---|---|---|

---

## Worked example (fictional)

Scope: Azure, West Europe primary, North Europe DR. Hub-spoke with Azure Firewall Premium. ExpressRoute 1 Gbps x2 (two peering locations) to on-prem 10.0.0.0/12.

| Block | Purpose | Region | Allocated to | Status |
|---|---|---|---|---|
| 10.64.0.0/14 | Azure supernet | all | Azure | reserved |
| 10.64.0.0/22 | Hub | West Europe | vnet-hub-weu | in use |
| 10.65.0.0/16 | Prod spokes | West Europe | 256 x /24 | in use (14 allocated) |
| 10.66.0.0/16 | Non-prod spokes | West Europe | 256 x /24 | in use (31 allocated) |
| 10.67.0.0/16 | DR | North Europe | mirror of prod | reserved |

Hub subnets: AzureFirewallSubnet 10.64.0.0/26, GatewaySubnet 10.64.0.64/27, AzureBastionSubnet 10.64.0.128/26, snet-dns-inbound 10.64.1.0/28, snet-dns-outbound 10.64.1.16/28.

Flows:
- Spoke default route 0.0.0.0/0 → 10.64.0.4 (firewall). BGP route propagation disabled on spoke route tables so on-prem routes cannot bypass the firewall.
- Egress allow-list: `*.ubuntu.com`, `packages.microsoft.com`, `<registry>.azurecr.io`, `login.microsoftonline.com`. Everything else denied and logged.
- Spoke-to-spoke denied except `rg-payments-prod` → `rg-ledger-prod` on 443.

Decision recorded: Virtual WAN considered and rejected for now because the team needs custom firewall rule hierarchies and UDR control in spokes; revisit when spoke count passes 50.

## Done when

- [ ] Address plan has no overlaps (checked against IPAM and on-prem list)
- [ ] Every flow in section 3 maps to a rule in code
- [ ] Diagram matches deployed state (checked with effective routes on one VM per spoke)
- [ ] Security engineering reviewed sections 3 and 5
- [ ] Linked from the landing zone README

Controls: NIST 800-53 SC-7, SC-7(4), SC-7(5), AC-4, AU-12, CM-8. CIS Azure 6.x / CIS AWS 5.x (networking sections).
