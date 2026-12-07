---
title: Suspicious OAuth App Consent
role: soc-analyst
type: runbook
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Suspicious OAuth App Consent

Decide whether a consent grant to an Entra ID application is an illicit consent attack, and cut the app's access if it is.

Use when: an alert fires on a new consent, a user reports an app they did not expect, or a hunt finds a grant with mail, files or directory scopes from an unverified publisher. ATT&CK: T1528, sometimes with T1098.001 if the app was given new credentials.

## Trigger

AuditLogs operations such as "Consent to application", "Add delegated permission grant", "Add app role assignment to service principal" or a Defender for Cloud Apps app governance alert.

## Preconditions

- Read access to AuditLogs, MicrosoftGraphActivityLogs (must be enabled in diagnostic settings), AADServicePrincipalSignInLogs.
- Graph PowerShell with `Application.ReadWrite.All`, `DelegatedPermissionGrant.ReadWrite.All`, `AppRoleAssignment.ReadWrite.All` for containment, or the matching admin role. If you do not hold these, the IAM team acts on your request.

## Steps

1. Find the consent and what it granted.
```kql
AuditLogs
| where TimeGenerated > ago(7d)
| where OperationName in ("Consent to application", "Add delegated permission grant", "Add app role assignment to service principal")
| extend Actor = tostring(InitiatedBy.user.userPrincipalName), AppName = tostring(TargetResources[0].displayName),
         SpId = tostring(TargetResources[0].id), Props = TargetResources[0].modifiedProperties
| project TimeGenerated, OperationName, Actor, AppName, SpId, Props, Result
| sort by TimeGenerated desc
```
In `Props`, look for `ConsentAction.Permissions` and `ConsentContext.IsAdminConsent`.

2. Rate the scopes.

| Scope pattern | Risk |
|---|---|
| openid, profile, email, User.Read | Low on its own |
| offline_access with any data scope | Raises risk: long-lived refresh token |
| Mail.Read, Mail.ReadWrite, Mail.Send, MailboxSettings.ReadWrite | High: BEC and data theft |
| Files.Read.All, Files.ReadWrite.All, Sites.Read.All | High: data theft |
| Directory.ReadWrite.All, RoleManagement.ReadWrite.Directory, AppRoleAssignment.ReadWrite.All | Critical: tenant takeover path |
| Any application permission (app role) granted by admin consent | High: works without a user |

3. Look at the app itself.
```powershell
Connect-MgGraph -Scopes "Application.Read.All","DelegatedPermissionGrant.ReadWrite.All","AppRoleAssignment.ReadWrite.All"
$sp = Get-MgServicePrincipal -ServicePrincipalId <sp-object-id>
$sp | Select-Object DisplayName, AppId, AppOwnerOrganizationId, PublisherName, VerifiedPublisher, AccountEnabled, ReplyUrls
Get-MgOauth2PermissionGrant -Filter "clientId eq '<sp-object-id>'" | Select-Object Id, ConsentType, PrincipalId, Scope
Get-MgServicePrincipalAppRoleAssignment -ServicePrincipalId <sp-object-id>
```
Suspicious: owner tenant is not yours and not a known vendor, no verified publisher, reply URLs on free hosting or odd domains, display name imitating a known product, many users consenting in a short window.

4. Did the app use its access?
```kql
MicrosoftGraphActivityLogs
| where TimeGenerated > datetime(<consent-time>)
| where AppId == "<app-id>"
| summarize Requests = count(), FirstCall = min(TimeGenerated), LastCall = max(TimeGenerated) by IPAddress, RequestMethod, UserId
```
```kql
AADServicePrincipalSignInLogs
| where TimeGenerated > datetime(<consent-time>)
| where AppId == "<app-id>"
| summarize count() by IPAddress, ResultType
```
Delegated access also appears as non-interactive user sign-ins:
```kql
AADNonInteractiveUserSignInLogs
| where TimeGenerated > datetime(<consent-time>)
| where AppId == "<app-id>"
| summarize count() by UserPrincipalName, IPAddress, ResultType
```

5. How many users consented?
```kql
AuditLogs
| where TimeGenerated > ago(30d)
| where OperationName == "Consent to application"
| where tostring(TargetResources[0].id) == "<sp-object-id>"
| summarize Users = make_set(tostring(InitiatedBy.user.userPrincipalName), 100)
```

6. Contain (read first, then act). The read commands are in step 3.
   ⚠️ Remove each delegated grant:
```powershell
Get-MgOauth2PermissionGrant -Filter "clientId eq '<sp-object-id>'" | ForEach-Object { Remove-MgOauth2PermissionGrant -OAuth2PermissionGrantId $_.Id }
```
   ⚠️ Remove application permission assignments:
```powershell
Get-MgServicePrincipalAppRoleAssignment -ServicePrincipalId <sp-object-id> | ForEach-Object { Remove-MgServicePrincipalAppRoleAssignment -ServicePrincipalId <sp-object-id> -AppRoleAssignmentId $_.Id }
```
   ⚠️ Disable the service principal so no new tokens are issued:
```powershell
Update-MgServicePrincipal -ServicePrincipalId <sp-object-id> -AccountEnabled:$false
```
   Then revoke sessions for each user who consented: `Revoke-MgUserSignInSession -UserId <upn>`. Do not delete the service principal; deletion removes evidence and IAM decides that later.

## Verification

- `Get-MgOauth2PermissionGrant -Filter "clientId eq '<sp-object-id>'"` returns nothing.
- `(Get-MgServicePrincipal -ServicePrincipalId <sp-object-id>).AccountEnabled` is False.
- No MicrosoftGraphActivityLogs rows for the app id after the containment time (allow up to one access token lifetime).

## Rollback

If the app turns out to be a legitimate vendor tool: re-enable with `Update-MgServicePrincipal -ServicePrincipalId <sp-object-id> -AccountEnabled:$true` and have an admin re-consent through the normal app approval process (do not recreate grants by hand).

## Evidence to keep

- Consent audit events (step 1), app properties and grant list before removal (step 3), Graph activity export (step 4), list of consenting users.

## Escalate when

- The app made any data calls (step 4 returns rows for mail or files endpoints).
- Admin consent or any Directory, RoleManagement or AppRoleAssignment scope.
- More than one user consented.
