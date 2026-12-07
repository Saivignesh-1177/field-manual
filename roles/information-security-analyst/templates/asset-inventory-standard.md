---
owner: <role, e.g. Information Security Analyst>
approver: <role, e.g. Head of IT and Head of Security>
version: 1.0
last_reviewed: <yyyy-mm-dd>
next_review: <yyyy-mm-dd, 12 months on>
classification: Internal
---

# Asset inventory standard

Defines which assets must be inventoried, the minimum fields for each, which system is the source of truth, and how the inventory is reconciled so it stays true.

Use when: setting up or fixing an asset inventory, preparing for CM-8 / A.5.9 audit testing, or arguing about who owns an untracked device.

> Instructions: an inventory is only as good as its reconciliation. Pick a system of record per asset class, define fields, then define the reconciliation. The spreadsheet or CMDB is the output, not the input. Delete blockquotes before publishing.

---

## 1. Purpose and control mapping

Every asset that stores, processes or gives access to organisational data is known, owned, and covered by baseline controls (EDR, encryption, patching, logging).

| Requirement | Reference |
|---|---|
| Inventory of system components | NIST SP 800-53 CM-8, CM-8(1), CM-8(3) |
| Inventory of information and associated assets; ownership | ISO/IEC 27001:2022 A.5.9 |
| Acceptable use and return of assets | ISO/IEC 27001:2022 A.5.10, A.5.11 |
| Enterprise asset and software inventory | CIS Controls v8 1.1, 2.1 |
| Inventory of system components in scope for PCI DSS | PCI DSS 4.0.1 12.5.1 |
| Device and media controls (healthcare) | HIPAA 45 CFR 164.310(d)(1) |
| Asset identification and management | SOC 2 TSC CC6.1 |

## 2. Asset classes and systems of record

> One system of record per class. Other systems are for reconciliation.

| Class | Examples | System of record | Reconciled against |
|---|---|---|---|
| End-user devices | Laptops, desktops, phones, tablets | MDM | EDR, IdP device list, purchasing / finance |
| Servers and VMs (on-prem) | Hypervisor guests, physical servers | CMDB / virtualisation manager | EDR, vuln scanner, network scan |
| Cloud resources | VMs, containers, functions, databases, storage | Cloud provider APIs (resource graph / config inventory) | CSPM, IaC state |
| Network devices | Firewalls, switches, APs | Network management system | Network scan, config backup tool |
| SaaS applications | Any app holding org data | IdP app catalogue + finance spend | CASB / SSO logs, expense reports |
| Identities (non-human) | Service principals, API keys, service accounts | IdP / cloud IAM | See IAM service identity standard |
| AI tools and models | Approved AI assistants, hosted models, model endpoints | SaaS catalogue + cloud inventory, tagged `ai` | Proxy logs, expense reports |
| Data stores | Shared drives, buckets, databases with classification | Data catalogue | DLP, cloud inventory |

## 3. Minimum fields

| Field | Required for | Notes |
|---|---|---|
| Asset ID | All | Immutable, system generated |
| Name / hostname | All | |
| Class and type | All | From section 2 |
| Owner (business) | All | A role or team, not a person who may leave |
| Custodian (technical) | All | Team that patches and runs it |
| Data classification (highest held) | All | Public / Internal / Confidential / Restricted |
| Environment | Servers, cloud | prod / non-prod |
| Location or region | All | Office, country, cloud region |
| Serial number | Hardware | |
| Assigned user | End-user devices | |
| OS and version | Compute | |
| EDR status | Compute | Healthy / missing / stale |
| Encryption status | End-user devices, data stores | |
| Last seen | All | From the system of record |
| Internet exposed | Servers, cloud, network | Y/N |
| In-scope tags | All | e.g. `pci`, `hipaa`, `soc2` |
| Lifecycle state | All | Ordered / in use / in repair / lost / retired / disposed |
| Disposal evidence | Hardware | Wipe certificate ID |

## 4. Rules

Time limits and thresholds in sections 4 and 5 are suggested defaults, tune to your environment.

1. Nothing connects to production or holds Confidential data without an inventory record and an owner.
2. New SaaS with org data needs an IdP app entry before go-live. Expense claims for unlisted SaaS are flagged monthly.
3. Lost or stolen devices move to state `lost` within 1 business day and follow [lost-device](../runbooks/lost-device.md).
4. Retired hardware is wiped to NIST SP 800-88 guidance and the wipe certificate ID is recorded before state `disposed`.
5. Assets not seen for 30 days are reviewed; 90 days without a reason, they are retired in the record and access is removed.

## 5. Reconciliation

> This is the part that keeps the inventory honest. Automate it as soon as you can; do it by export until then.

| Check | Frequency | Method | Threshold to act |
|---|---|---|---|
| MDM devices vs EDR devices | Weekly | Match on serial number or device ID | Any device in MDM missing from EDR |
| IdP-registered devices vs MDM | Weekly | Match on device ID | Any unmanaged device with sign-ins in last 7 days |
| Purchasing vs MDM | Monthly | Match serial numbers on new hardware | Purchased more than 14 days ago, not in MDM |
| Cloud inventory vs CMDB / tags | Weekly | Resources missing `owner` or `data-class` tag | Any untagged prod resource |
| Network scan vs inventory | Monthly | IPs responding that map to no record | Any unknown host on server or user VLANs |
| Finance SaaS spend vs IdP apps | Monthly | Vendor name match | Any recurring spend with no app entry |

Accuracy metric: `assets matched across all applicable sources / unique assets seen in any source`. Target above 95%.

## 6. Exceptions

Devices that cannot run EDR or be enrolled (lab equipment, OT, some appliances) get a [security exception](../../../shared/security-exception.md) with compensating controls (network segmentation, monitoring) and an expiry.

---

## Worked example

> Fictional: Northwind Logistics, November 2026 reconciliation.

| Source | Count |
|---|---|
| MDM (Intune) devices | 1,612 |
| EDR (Defender) devices | 1,571 |
| IdP-registered devices with sign-ins in 7 days | 1,655 |
| Hardware purchased in last 90 days | 118 |
| Unique devices seen in any source | 1,702 |
| Matched across all applicable sources | 1,598 |

Accuracy: 1,598 / 1,702 = **93.9%** (target 95%, amber).

Findings and actions:

| Gap | Count | Cause | Action | Owner |
|---|---|---|---|---|
| In MDM, not in EDR | 41 | Shared kiosk profile excluded EDR onboarding | Add EDR onboarding to kiosk profile | Endpoint team |
| IdP-registered, not in MDM | 43 | Personal phones registering for mail | Conditional access: require compliant or app-protected device for mail | IAM Engineer |
| Purchased, not in MDM after 14 days | 9 | Stock held in storeroom | Mark `ordered` state; no action | IT Asset |
| Untagged prod cloud resources | 27 | Created by a pipeline without tag policy | Enforce tag policy (deny on create) | Cloud platform |
| Recurring SaaS spend with no IdP app | 3 | Team-bought design and survey tools | Vendor review then SSO, or cancel | GRC + app owner |

---

## Done when

- [ ] Each asset class has exactly one system of record.
- [ ] Minimum fields agreed and present in the system of record.
- [ ] Owners are roles or teams, not individuals.
- [ ] Reconciliation checks scheduled with thresholds and owners.
- [ ] Accuracy metric calculated and in the monthly metrics report.
- [ ] Disposal process records wipe evidence.
- [ ] Exceptions recorded with expiry.
- [ ] Standard approved and published.
