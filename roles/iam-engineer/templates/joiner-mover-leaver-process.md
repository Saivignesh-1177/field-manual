---
title: Joiner / mover / leaver (JML) process
owner: <iam-engineering-team>
process_owner: <hr-operations>
version: 1.0
last_reviewed: <yyyy-mm-dd>
next_review: <yyyy-mm-dd, annual>
classification: internal
---

# Joiner / mover / leaver (JML) process

Purpose: define the triggers, systems, SLAs, and checks that create, change, and remove access as people join, move, and leave.
Use when: designing or auditing identity lifecycle, automating HR-to-IdP provisioning, or investigating why a leaver still had access.

> How to use: fill section 1 with your systems of record, section 2 with your actual flow, section 3 with SLAs you can measure. Section 4 is the list auditors sample against; make sure each row produces evidence automatically. HR owns the trigger; IAM owns everything after the trigger.

Anchors: NIST SP 800-53 AC-2, AC-2(1), AC-2(2), AC-2(3), PS-4, PS-5, IA-4; ISO/IEC 27001:2022 A.5.16, A.5.18, A.6.5; SOC 2 CC6.2, CC6.3; PCI DSS 4.0.1 8.2.2, 8.2.4, 8.2.5, 8.2.6.

---

## 1. Systems of record

| Item | Value |
|---|---|
| Authoritative source for people | HRIS: `<hris-name>` |
| Authoritative source for contractors | `<vendor-management-system>` or HRIS contingent worker module |
| Identity provider(s) | Entra ID / Okta |
| Provisioning method to IdP | HR-driven inbound provisioning / directory sync from AD / Okta HR-as-a-master |
| Downstream provisioning | SCIM to SaaS, group push, AWS Identity Center via SCIM |
| Apps with local accounts (not covered by SCIM) | from [catalogue](role-entitlement-catalogue.md) "Local account possible = Y" |
| Unique identifier | `employeeId` immutable; UPN can change on name change, employeeId never does |

## 2. Flow

### Joiner
1. HR record reaches "hired" with start date. Pre-hire sync creates the identity **disabled** up to [7] days before start.
2. Birthright roles assigned from attributes (department, job code, location, employee type).
3. On start date 00:00 local, account enabled. Temporary Access Pass issued to manager or delivered via onboarding portal; user registers phishing-resistant or authenticator MFA on day 1 (CA-BASE-05 protects registration).
4. Anything beyond birthright goes through [access request](access-request-approval.md).

### Mover
1. HR change to department, job code, or manager triggers mover event.
2. New birthright roles added immediately.
3. Old birthright roles removed after a transition window of [14] days, unless the old manager extends once by up to [30] days.
4. Requestable access from the previous role is flagged for review by the new manager within [14] days; unreviewed items are removed.
5. Privileged eligibility is removed at the mover event and re-requested if still needed.

### Leaver
1. HR sets termination with effective date and time. For involuntary or high-risk leavers HR calls IAM on-call for an immediate disable (no waiting for the sync cycle).
2. At effective time: disable IdP account, revoke sessions and refresh tokens, remove MFA methods, remove from all groups (keep a snapshot), disable devices.
3. Downstream: SCIM deprovision fires; local-account apps get a ticket per app owner with a [24] h SLA.
4. Cloud: remove from Identity Center groups; deactivate any IAM user keys and console passwords in legacy accounts; transfer ownership of service principals and app registrations the leaver owned.
5. Mailbox converted to shared or retained per legal hold policy; OneDrive/Drive access delegated to manager for [30] days.
6. Account deleted after [30] days (soft-delete restores for a further 30 in Entra), unless legal hold.

## 3. SLAs and measures

| Event | SLA | Measured as | Target |
|---|---|---|---|
| Joiner ready on day 1 | Account and birthright access working at start time | joiners with working access at start / joiners | 98% |
| Mover old access removed | 14 days after move | movers with old birthright removed by day 14 / movers | 100% |
| Leaver IdP disable (standard) | 4 h after effective time | p95 of disable timestamp minus effective timestamp | < 4 h |
| Leaver IdP disable (involuntary) | 15 min after HR call | each event | < 15 min |
| Leaver local-account apps | 24 h | tickets closed in 24 h / tickets | 100% |
| Contractors without end date | none allowed | contractors with blank end date | 0 |

Reconciliation, weekly: HR terminations in the last 30 days vs enabled accounts in every system with a user list. Any match is an incident ticket, not a cleanup task.

## 4. Controls auditors test

| Control | Evidence produced | Frequency |
|---|---|---|
| Access granted only after approved hire record | Provisioning log linking employeeId to HR record | per joiner |
| Access removed on termination within SLA | HR effective time + IdP audit "Disable account" time | per leaver, sampled |
| Movers lose prior access | Group membership history before/after | per mover, sampled |
| Inactive accounts disabled | Monthly stale sweep output | monthly |
| Weekly leaver reconciliation | Signed-off reconciliation sheet | weekly |

## 5. Leaver commands (manual path, when automation fails)

Read first:
```powershell
Connect-MgGraph -Scopes "User.ReadWrite.All","Directory.Read.All","Device.ReadWrite.All"
$u = Get-MgUser -UserId <upn> -Property "id,accountEnabled,onPremisesSyncEnabled"
Get-MgUserMemberOf -UserId $u.Id -All | ForEach-Object { [pscustomobject]@{Id=$_.Id; Name=$_.AdditionalProperties.displayName} } | Export-Csv "leaver-<employee-id>-groups.csv" -NoTypeInformation
Get-MgUserOwnedObject -UserId $u.Id -All | ForEach-Object { $_.AdditionalProperties.'@odata.type' + ' ' + $_.AdditionalProperties.displayName }   # apps/SPs/groups they own
```
Then change ⚠️:
```powershell
# If onPremisesSyncEnabled is True, disable in AD instead; a cloud change will be overwritten on next sync
Update-MgUser -UserId $u.Id -AccountEnabled:$false
Revoke-MgUserSignInSession -UserId $u.Id
Get-MgUserRegisteredDevice -UserId $u.Id | ForEach-Object { Update-MgDevice -DeviceId $_.Id -AccountEnabled:$false }
```
```bash
curl -s -X POST -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/lifecycle/deactivate"     # ⚠️ deprovisions in all SCIM-connected apps
aws identitystore list-group-memberships-for-member --identity-store-id <store-id> --member-id UserId=<identity-store-user-id>   # read: Identity Center groups
```
Note: `Update-MgDevice` on registered devices needs `Device.ReadWrite.All` and a suitable admin role; skip if Intune handles device retirement.

---

## Worked example: leaver record (fictional)

| Field | Value |
|---|---|
| Employee ID | 100482 |
| Type | Involuntary, high-risk (access to payment systems) |
| HR call to IAM on-call | 2026-11-18 16:02Z |
| Effective time | 2026-11-18 16:30Z |
| Entra disabled + sessions revoked | 2026-11-18 16:09Z (7 min) |
| Okta deactivated (SCIM to 14 apps) | 2026-11-18 16:11Z; 14/14 apps confirmed deprovisioned by 16:40Z |
| Local-account apps | ERP local admin (ticket FIN-883, closed 2026-11-18 17:20Z); payment gateway merchant portal (ticket PAY-210, closed 2026-11-19 09:05Z) |
| AWS | Identity Center groups removed via Entra sync; legacy IAM user `svc-report-100482` found in `<account-id>` with active key last used 2026-11-17: key deactivated 16:25Z, ownership moved to Finance data team, rotation ticket raised |
| Owned objects | 1 app registration (`finance-report-exporter`), owner changed to `grp-finance-data-owners` |
| Mailbox | converted to shared, delegated to manager for 30 days |
| Deletion scheduled | 2026-12-18 |
| Lesson | Personal IAM users named after employees still exist in legacy accounts; added to monthly stale sweep scope. |

---

## Done when

- [ ] Every system with users appears in section 1 or in the catalogue with a provisioning method.
- [ ] Leaver path tested end to end in the last quarter with timestamps.
- [ ] Involuntary leaver path has a phone/pager route to IAM on-call and was used or drilled.
- [ ] Weekly reconciliation running and signed off.
- [ ] Contractor end dates mandatory in the source system.
- [ ] Mover removal is automatic, not dependent on someone remembering.
