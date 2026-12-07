---
template: evidence-request-list
owner: <GRC lead role>
version: 1.0
last_reviewed: <YYYY-MM-DD>
next_review: <YYYY-MM-DD>
classification: Internal
---

# Evidence Request List (PBC list)

Purpose: track every piece of evidence an auditor or internal tester needs, who supplies it, when, and whether it was accepted.
Use when: starting an audit, an internal control test cycle, or a customer audit. One list per engagement.

> PBC means "provided by client". Agree the list format with the auditor at kickoff so you can import their requests directly. Never send evidence by email attachment if the auditor offers a portal; the portal is your delivery record.

## 1. Engagement header

| Field | Value |
|---|---|
| Engagement | <for example SOC 2 Type II 2026> |
| Period under review | <start> to <end> |
| Auditor | <firm placeholder> |
| GRC coordinator (role) | |
| Evidence portal / folder | <link> |
| Fieldwork window | <dates> |
| Status meeting | <day/time, weekly> |

## 2. Request fields

| Field | Rule |
|---|---|
| Request ID | Auditor's ID if given, else ERL-<nn> |
| Control ID | Internal control ID plus framework ID |
| Request | What is asked, copied from the auditor's wording into your own summary |
| Type | Population / Sample / Configuration / Policy / Walkthrough |
| Provider (role) | One person's role, not a team |
| Source system and method | Console path, CLI command, report name |
| Due date | |
| Status | Not started / In progress / Submitted / Accepted / Re-requested |
| Submitted file(s) | Path and SHA-256 |
| Auditor comments | |

## 3. Standard requests by zone

> Start from this list; most audits ask for most of it. Pre-collect anything marked "P" (population) before kickoff.

| Zone | Typical request | Type | Usual provider | Source |
|---|---|---|---|---|
| Governance | Information security policy set with approval dates | Policy | GRC | Policy library |
| Governance | Risk assessment and register, with last committee minutes | Policy | GRC | GRC tool |
| Governance | Org chart and security roles | Policy | HR / GRC | HRIS |
| Governance | Vendor inventory and reviews for critical vendors | P + Sample | GRC | Vendor register |
| Governance | Security awareness completion records | P | InfoSec Analyst | LMS export |
| Identity | List of all users with access to in-scope systems | P | IAM Engineer | IdP export, credential report |
| Identity | New hires in period and access approvals | P + Sample | IAM / HR | HRIS joiner report + tickets |
| Identity | Terminations in period and access removal timestamps | P + Sample | IAM / HR | HRIS leaver report + IdP audit log |
| Identity | Quarterly access review records | Sample | GRC | Review tickets |
| Identity | Privileged account list and justification | P | IAM | PIM report, cloud role export |
| Identity | MFA enforcement configuration | Configuration | IAM | Conditional Access export |
| Network | Firewall / security group rule review evidence | Sample | Network / Cloud | Rule export + review ticket |
| Data | Encryption at rest and in transit configuration | Configuration | Cloud | KMS, storage, TLS config |
| Data | Backup job success and restore test | P + Sample | SRE | Backup console report |
| Workload | Vulnerability scan results and remediation tickets | P + Sample | Cloud / SecOps | Scanner export |
| Workload | Hardening baseline and compliance state | Configuration | Cloud | Policy compliance report |
| Workload | EDR / anti-malware coverage | P | SecOps | EDR console export |
| Delivery | Change population and samples with approval | P + Sample | DevOps | Git provider, CD tool |
| Delivery | Branch protection / ruleset configuration | Configuration | DevOps | `gh api` output |
| Detection & Response | Incident log and samples with postmortems | P + Sample | SOC | Case system |
| Detection & Response | Log sources and retention settings | Configuration | SOC / Cloud | SIEM config |
| Detection & Response | IR plan and last tabletop record | Policy | GRC / SOC | Document library |
| AI Systems | AI system inventory and approved-use list | Policy | GRC | Register |

## Worked example

> Fictional excerpt, SOC 2 Type II, period 2026-01-01 to 2026-09-30.

| ID | Control | Request | Type | Provider | Source / method | Due | Status | File and hash | Auditor comment |
|---|---|---|---|---|---|---|---|---|---|
| ERL-04 | IAM-05 / CC6.2 | Population of terminated employees in period with termination date | Population | HR Ops Manager | HRIS report "Terminations by date", exported CSV | 2026-10-06 | Accepted | ev/ERL-04/terms.csv sha256:9f1c... | |
| ERL-05 | IAM-05 / CC6.2 | For 25 sampled leavers, timestamp of IdP account disable | Sample | IAM Engineer | `Get-MgAuditLogDirectoryAudit -Filter "activityDisplayName eq 'Disable account'"` per user | 2026-10-13 | Re-requested | ev/ERL-05/ | Two samples show disable 4 days after termination; provide explanation |
| ERL-12 | CHG-02 / CC8.1 | Population of production changes | Population | Eng Productivity Lead | `gh pr list` script in CHG-02 workpaper | 2026-10-06 | Accepted | ev/ERL-12/population.tsv | |
| ERL-19 | BCK-01 / A1.2 | Evidence of quarterly restore test | Sample | SRE Lead | Restore test tickets Q1-Q3 | 2026-10-13 | Submitted | ev/ERL-19/ | |
| ERL-23 | POL-01 / CC5.3 | Policies with approval dates | Policy | GRC Analyst | Policy library PDF exports with approval page | 2026-10-01 | Accepted | ev/ERL-23/ | |

Follow-up for ERL-05: the two late disables were contractors whose end dates were not entered in HRIS until after their last day. Response: root cause explained, POA-2026-066 raised to add contractor end dates to the access request form. Auditor will note as a deviation; control conclusion still pending sample expansion.

## Done when

- [ ] Every auditor request has one provider role and a due date.
- [ ] Populations submitted before samples are requested, with source and count.
- [ ] Each file is named by request ID and hashed.
- [ ] Sensitive data redacted (PHI, PAN, secrets) with redaction noted.
- [ ] Re-requests answered within 2 business days with root cause, not just new files.
- [ ] Deviations are logged in the [POA&M](poam.md) the same day they are known.
- [ ] Final list archived with the audit report.
