---
title: Privileged access standard (PIM / JIT)
owner: <iam-engineering-team>
approver: <ciso-or-delegate>
version: 1.0
effective: <yyyy-mm-dd>
next_review: <yyyy-mm-dd, annual>
classification: internal
---

# Privileged access standard (PIM / JIT)

Purpose: define which access counts as privileged, how it is granted just in time, and what logging and review applies.
Use when: writing or updating the privileged access standard, configuring Entra PIM, Okta governance, or AWS Identity Center, or answering an auditor on AC-6.

> How to use: replace the bracketed values with your numbers. Keep the tier table and the settings table; they are what engineers configure from. Anything that cannot meet this standard needs a [security exception](../../../shared/security-exception.md) with an expiry.

Anchors: NIST SP 800-53 AC-2(7), AC-6(1), AC-6(2), AC-6(5), AC-6(7), AC-6(9), IA-2(1); ISO/IEC 27001:2022 A.8.2, A.8.5, A.5.18; SOC 2 CC6.1, CC6.3; PCI DSS 4.0.1 7.2.1, 7.2.2, 8.4.1; CIS Controls v8 5.4, 6.5.

---

## 1. Scope

Applies to every human and non-human identity that can change identity configuration, security controls, production infrastructure, or read Restricted data in bulk, across: Entra ID, Okta, Azure, AWS, GCP, Kubernetes clusters, CI/CD systems, and SaaS admin consoles.

## 2. Tiers

| Tier | Definition | Examples | Required controls |
|---|---|---|---|
| T0 | Control of identity or of all cloud estates. Compromise = full tenant compromise. | Entra Global Admin, Privileged Role Admin, Privileged Authentication Admin, Conditional Access Admin; Okta Super Admin; AWS Organizations management account admin; Azure Owner at root management group; Domain Admins (if AD exists) | Dedicated admin account, eligible-only, approval to activate, phishing-resistant MFA, compliant privileged workstation, max 4 h activation, alert on every activation |
| T1 | Admin on a workload, subscription, account, cluster, or data store | AWS AdministratorAccess in a member account, Azure Owner/Contributor on prod subscription, cluster-admin, DB owner | Eligible-only, justification + ticket, phishing-resistant MFA, max 8 h activation, weekly activation review |
| T2 | Standard user access | Employee apps, read-only dashboards | Standard MFA and CA baseline |

## 3. Rules

1. No standing T0 assignments. Only the two break-glass accounts hold permanent Global Admin ([runbook](../runbooks/break-glass-account-use.md)).
2. T0 uses a separate cloud-only admin account (`adm-<id>@<tenant>.onmicrosoft.com` style), not synced from on-premises AD, not mail-enabled, no licences that give mailbox or Teams.
3. Activation requires: MFA at activation (phishing-resistant authentication strength), justification, ticket number, and for T0 an approver from a group that excludes the requester.
4. Maximum activation: T0 [4] hours, T1 [8] hours. No extension without new activation.
5. Eligibility expires: T0 [180] days, T1 [365] days, renewed through access review.
6. Non-human identities do not get T0 roles. Automation that needs directory writes uses the narrowest Graph application permission and a [service identity](service-identity-standard.md) with an owner.
7. Every activation and permanent assignment raises an event in the SIEM. Assignments made outside PIM raise a high-severity alert.
8. Privileged sessions come from a compliant device in the privileged access group (Intune compliance + device filter in CA).
9. Quarterly review of all eligible and active T0/T1 assignments (the campaign is run by GRC per the quarterly access review runbook in [roles/grc-analyst/runbooks](../../grc-analyst/runbooks/); IAM supplies the tooling and applies removals).

## 4. Platform settings

| Setting | Entra PIM (directory roles and PIM for Groups) | AWS | Okta |
|---|---|---|---|
| Eligible vs active | Eligible assignments only for T0/T1 | Identity Center permission sets assigned to groups; group membership via Entra PIM for Groups or Okta governance | Admin roles assigned to groups; group membership time-bound via Okta Identity Governance or access request flow |
| Max activation | Role setting "Activation maximum duration" 4 h / 8 h | Permission set session duration 1-4 h | Admin session lifetime set in admin console authentication policy |
| MFA on activation | Require authentication context mapped to CA policy with phishing-resistant strength | Identity Center federated to IdP; IdP enforces | Admin console app sign-on policy: phishing-resistant authenticator |
| Approval | Required for T0, approver group `grp-pim-approvers-t0` | Enforced at IdP group request | Request workflow with approver |
| Justification + ticket | Required | Captured in IdP request | Captured in request |
| Notifications | Activation alert to security mailbox + SIEM | CloudTrail `AssumeRoleWithSAML` to SIEM | System log to SIEM |
| Permanent assignment alert | AuditLogs "Add member to role" outside PIM | `AttachUserPolicy`, `PutUserPolicy`, `CreateAccessKey` on admin principals | `user.account.privilege.grant` |

## 5. Read-only verification commands

```powershell
Connect-MgGraph -Scopes "RoleManagement.Read.Directory","RoleManagementPolicy.Read.Directory"
# Permanent active assignments to Global Administrator (expect only break-glass)
Get-MgRoleManagementDirectoryRoleAssignment -Filter "roleDefinitionId eq '62e90394-69f5-4237-9190-012177145e10'" -All
# Eligible schedules for all roles
Get-MgRoleManagementDirectoryRoleEligibilitySchedule -All | Select-Object PrincipalId, RoleDefinitionId, @{n='Ends';e={$_.ScheduleInfo.Expiration.EndDateTime}}
# Who is elevated right now
Get-MgRoleManagementDirectoryRoleAssignmentScheduleInstance -All | Where-Object AssignmentType -eq 'Activated'
```
```bash
aws iam list-entities-for-policy --policy-arn arn:aws:iam::aws:policy/AdministratorAccess   # expect no IAM users
aws sso-admin list-permission-sets --instance-arn <instance-arn>
aws sso-admin describe-permission-set --instance-arn <instance-arn> --permission-set-arn <ps-arn> --query 'PermissionSet.SessionDuration'
```

## 6. Metrics

| Metric | Formula | Target |
|---|---|---|
| Standing T0 | permanent active T0 assignments minus break-glass | 0 |
| Phishing-resistant on activation | T0/T1 activations with phishing-resistant auth / all T0/T1 activations | 100% |
| Out-of-band grants | role assignments not via PIM in period | 0 (each one investigated) |
| Activation without ticket | activations with blank or invalid ticket / activations | < 2% |

---

## Worked example (fictional: Example Corp, filled values)

| Item | Example Corp value |
|---|---|
| T0 roles in scope | Global Administrator, Privileged Role Administrator, Privileged Authentication Administrator, Conditional Access Administrator, Security Administrator, Exchange Administrator, Intune Administrator; Okta Super Admin and Org Admin; AWS management account `OrgAdmin` permission set |
| Admin accounts | 6 cloud-only `adm-` accounts for 6 platform/IAM engineers; 2 break-glass |
| T0 activation | 4 h, approval from `grp-pim-approvers-t0` (3 members, excludes eligible holders), auth context `c1` mapped to CA policy "CA-ADM-02 Phishing-resistant for privileged actions" |
| T1 activation | 8 h, no approval, justification + Jira key required |
| Eligibility expiry | T0 180 days, T1 365 days |
| Alerting | Sentinel analytics rule "Role assigned outside PIM" (High), "Break-glass sign-in" (High), "T0 activation" (Informational, daily digest) |
| Current state at adoption | 11 permanent Global Admins reduced to 2 (break-glass) over 3 weeks; 4 AWS IAM users with AdministratorAccess moved to Identity Center |
| Exceptions | EXC-2026-031: legacy backup appliance service account holds Exchange role until 2027-03-31; compensating: CA restricted to datacentre named location, credential in vault, rotated monthly |

---

## Done when

- [ ] Tier list covers every IdP, cloud, cluster, CI/CD, and SaaS admin role you have, not only Entra.
- [ ] Permanent T0 count equals number of break-glass accounts.
- [ ] Role settings exported (JSON) to the repo and diffed weekly.
- [ ] Out-of-PIM assignment alert tested by making a test assignment in a non-production tenant.
- [ ] Every exception has an owner, expiry, and compensating control.
- [ ] Standard approved and published; next review date set.
