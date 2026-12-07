---
title: Conditional access policy design
owner: <iam-engineering-team>
version: 1.0
last_reviewed: <yyyy-mm-dd>
next_review: <yyyy-mm-dd, semi-annual>
classification: internal
---

# Conditional access policy design

Purpose: design, document, and safely deploy a set of conditional access (CA) policies, with one design card per policy.
Use when: building a CA baseline, adding or changing a policy, or explaining to an auditor how authentication requirements are enforced. Written for Entra ID; the Okta mapping is in section 5.

> How to use: keep section 1 (principles) and section 2 (policy set) as the living design. Copy section 3 (design card) for each new or changed policy and attach it to the [change request](../../../shared/change-request.md). Store exported JSON in version control; the repo is the source of truth, the portal is the deployment target.

Anchors: NIST SP 800-53 AC-2(12), AC-7, AC-12, AC-17, IA-2(1), IA-2(2), IA-2(8); ISO/IEC 27001:2022 A.5.15, A.8.5; SOC 2 CC6.1, CC6.6; PCI DSS 4.0.1 8.4.1, 8.4.2, 8.4.3, 8.5.1.

---

## 1. Principles

1. **Deny by gap, not by list.** Baseline policies target All users and All resources; exclusions are the exception and every one is named in the card.
2. **Break-glass excluded from everything except its own policy** (phishing-resistant MFA only). See [break-glass runbook](../runbooks/break-glass-account-use.md).
3. **Report-only first.** Minimum 7 days in `enabledForReportingButNotEnforced`, reviewed in the CA insights workbook or sign-in logs, before `enabled`.
4. **One intent per policy.** Easier to read, test, and roll back.
5. **Exclusions via groups with owners and expiry**, never individual users added in the portal.
6. **Workload identities are separate.** User policies do not cover service principals; use workload identity CA (licence permitting) or network restrictions.
7. **Naming:** `CA-<area>-<nn> <intent>` where area is BASE, ADM, APP, GST, WID, DEV.

## 2. Policy set (baseline)

| ID | Intent | Users | Resources | Conditions | Grant / session | State |
|---|---|---|---|---|---|---|
| CA-BASE-01 | Block legacy authentication | All users, excl. break-glass | All resources | Client apps: Exchange ActiveSync, Other clients | Block | |
| CA-BASE-02 | MFA for all users | All users, excl. break-glass | All resources | none | Authentication strength: MFA | |
| CA-BASE-03 | Block high user risk until remediated | All users, excl. break-glass | All resources | User risk: High | Require password change + MFA (risk remediation) | |
| CA-BASE-04 | MFA on medium/high sign-in risk | All users, excl. break-glass | All resources | Sign-in risk: Medium, High | MFA, sign-in frequency every time | |
| CA-BASE-05 | Secure MFA registration | All users, excl. break-glass | User action: Register security information | Locations: not trusted named locations | MFA or Temporary Access Pass | |
| CA-BASE-06 | Block device code flow | All users, excl. break-glass and exception group | All resources | Authentication flows: Device code flow | Block | |
| CA-ADM-01 | Phishing-resistant MFA for admin roles | Directory roles: T0 + T1 list | All resources | none | Authentication strength: Phishing-resistant MFA | |
| CA-ADM-02 | Phishing-resistant for privileged actions | All users | Authentication context `c1` (PIM T0 activation) | none | Authentication strength: Phishing-resistant MFA | |
| CA-ADM-03 | Admins from compliant device | Directory roles: T0 | All resources | none | Require compliant device | |
| CA-DEV-01 | Compliant or hybrid-joined device for Office and business apps | All members | Office 365 + tagged apps | Device platforms: Windows, macOS, iOS, Android | Compliant device OR hybrid joined | |
| CA-DEV-02 | Token protection for desktop sign-ins | Pilot group | Exchange, SharePoint, Teams | Device platforms: Windows | Session: require token protection | |
| CA-GST-01 | Guests: MFA and limited session | Guests and external users | All resources | none | MFA; sign-in frequency 12 h | |
| CA-APP-01 | Block access from unsupported countries | All users, excl. break-glass and travel exception group | All resources | Locations: named location "Blocked countries" | Block | |

> Notes: Microsoft enforces MFA for its admin portals and Azure management plane independently of your CA; CA-BASE-02 still matters for all other apps. Sign-in risk and user risk conditions require Entra ID P2. Token protection and authentication flows conditions: confirm current platform and app support in Microsoft docs before enforcing.

## 3. Policy design card (copy per policy)

| Field | Value |
|---|---|
| Policy ID and name | |
| Intent (one sentence) | |
| Threat addressed | e.g. password spray, token replay, MFA fatigue |
| Users included | |
| Users excluded + reason + exception ID | |
| Target resources / user actions / auth context | |
| Conditions | |
| Grant controls | |
| Session controls | |
| Expected impact (from report-only) | number of sign-ins that would be blocked / challenged, top apps and users affected |
| Licence needed | P1 / P2 / Workload ID / none |
| Rollback | set state to `disabled` (command below) |
| Owner | |
| Report-only start / enforce date | |

## 4. Deploy and verify

```powershell
Connect-MgGraph -Scopes "Policy.Read.All","Policy.ReadWrite.ConditionalAccess","Application.Read.All"

# 1. Export current state (baseline for diff and rollback)
Get-MgIdentityConditionalAccessPolicy -All | ConvertTo-Json -Depth 10 | Out-File "ca-backup-$(Get-Date -Format yyyyMMdd).json"

# 2. Create new policy in report-only
$body = Get-Content .\policies\CA-BASE-01.json -Raw | ConvertFrom-Json -AsHashtable   # PowerShell 7+
New-MgIdentityConditionalAccessPolicy -BodyParameter $body

# 3. After review, enforce  ⚠️ changes who can sign in
Update-MgIdentityConditionalAccessPolicy -ConditionalAccessPolicyId <policy-id> -State enabled

# Rollback  ⚠️
Update-MgIdentityConditionalAccessPolicy -ConditionalAccessPolicyId <policy-id> -State disabled
```

Example JSON for `CA-BASE-01.json` (report-only):
```json
{
  "displayName": "CA-BASE-01 Block legacy authentication",
  "state": "enabledForReportingButNotEnforced",
  "conditions": {
    "users": { "includeUsers": ["All"], "excludeGroups": ["<breakglass-group-id>"] },
    "applications": { "includeApplications": ["All"] },
    "clientAppTypes": ["exchangeActiveSync", "other"]
  },
  "grantControls": { "operator": "OR", "builtInControls": ["block"] }
}
```

Report-only impact query (Sentinel / Log Analytics):
```kusto
SigninLogs
| where TimeGenerated > ago(7d)
| mv-expand CAP = ConditionalAccessPolicies
| where tostring(CAP.displayName) == "CA-BASE-01 Block legacy authentication"
| where tostring(CAP.result) == "reportOnlyFailure"
| summarize Hits = count() by UserPrincipalName, AppDisplayName, ClientAppUsed
| order by Hits desc
```

## 5. Okta mapping

| Entra concept | Okta equivalent |
|---|---|
| CA policy (all apps) | Global session policy (org sign-in) |
| CA policy targeted at apps | App sign-on policy (authentication policy) per app |
| Authentication strength | Authenticator constraints in authentication policy rules (e.g. phishing resistant, hardware protected) |
| Named locations | Network zones (IP and dynamic zones) |
| Compliant device | Device assurance policies + device context in policy rules |
| Report-only | No direct equivalent: test with a pilot group rule placed above the catch-all, then widen |

---

## Worked example: design card (fictional)

| Field | Value |
|---|---|
| Policy ID and name | CA-BASE-06 Block device code flow |
| Intent | Stop device code phishing by blocking the device code grant except for named conference room devices. |
| Threat addressed | Device code phishing campaigns that trick users into entering a code at the Microsoft device login page, giving the attacker tokens. |
| Users included | All users |
| Users excluded | `grp-ca-excl-breakglass` (break-glass, permanent); `grp-ca-excl-devicecode` (12 Teams Rooms resource accounts, EXC-2026-044, expires 2027-06-30, compensating: accounts restricted to office named location by CA-APP-03) |
| Target resources | All resources |
| Conditions | Authentication flows: Device code flow |
| Grant | Block |
| Session | none |
| Expected impact | 7-day report-only: 341 would-block events; 318 from Teams Rooms accounts (excluded), 19 from 3 engineers using Azure CLI `--use-device-code` (told to use browser or WAM login), 4 from unknown IPs on 2 accounts, escalated to SOC as possible phishing |
| Licence | P1 |
| Rollback | `Update-MgIdentityConditionalAccessPolicy -ConditionalAccessPolicyId <id> -State disabled` |
| Owner | IAM engineering |
| Report-only start / enforce | 2026-11-02 / 2026-11-16 |

---

## Done when

- [ ] Every policy has a design card with intent, threat, exclusions with exception IDs, and rollback.
- [ ] Break-glass group excluded from every policy except its own; verified with What If for one break-glass account.
- [ ] Report-only ran at least 7 days and impact was reviewed with numbers.
- [ ] Policy JSON committed; portal state matches repo (weekly diff job).
- [ ] Sign-in logs flowing to SIEM so blocked and report-only results are queryable.
- [ ] Help desk briefed on the user-facing error and the fix path before enforcement.
