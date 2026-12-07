# Runbook: compromised account (human identity)

Purpose: contain a compromised user identity across Entra ID, Okta, and AWS, remove attacker persistence, and restore the user safely.
Use when: SOC confirms or strongly suspects account takeover (impossible travel with success, MFA fatigue accepted, token replay, credential in a stealer log, BEC mailbox rules, user reports unknown MFA prompt they approved).

Owner: IAM on-call (identity workstream). Incident lead: SOC / IR. Anchors: NIST SP 800-53 IR-4, AC-2, IA-5; ISO/IEC 27001:2022 A.5.26; SOC 2 CC7.4.

---

## Trigger
- SOC incident ticket with severity and the affected `<upn>`, or
- Entra ID Protection user risk High, or Okta ThreatInsight/ITDR alert with successful sign-in, or
- User or manager report confirmed by SOC.

## Preconditions
- Incident ticket open; IAM on-call named as identity lead. Start a timeline now (UTC).
- You hold or can activate via PIM: User Administrator + Privileged Authentication Administrator (Entra; Privileged Authentication Admin is needed if the target is an admin), Okta org admin or a custom role with user lifecycle and factor reset, AWS IAM permissions in affected accounts.
- If the target is T0 (Global Admin, Okta Super Admin): page the security lead now; assume tenant-level persistence and widen scope (step 6).
- Do not tell the user by email on the compromised mailbox. Use phone or manager.

## Steps

### 1. Snapshot before you change anything (5 min)
```powershell
Connect-MgGraph -Scopes "User.ReadWrite.All","AuditLog.Read.All","UserAuthenticationMethod.ReadWrite.All","Directory.Read.All","IdentityRiskyUser.ReadWrite.All","MailboxSettings.Read","DelegatedPermissionGrant.ReadWrite.All"
$u = Get-MgUser -UserId <upn> -Property "id,userPrincipalName,accountEnabled,onPremisesSyncEnabled,signInActivity"
$u | Format-List
Get-MgUserAuthenticationMethod -UserId $u.Id | ForEach-Object { [pscustomobject]@{Id=$_.Id; Type=$_.AdditionalProperties.'@odata.type'; Created=$_.AdditionalProperties.createdDateTime} } | Export-Csv "ir-<ticket>-authmethods.csv" -NoTypeInformation
Get-MgAuditLogSignIn -Filter "userId eq '$($u.Id)'" -Top 500 | Select-Object CreatedDateTime, IPAddress, AppDisplayName, ClientAppUsed, @{n='Country';e={$_.Location.CountryOrRegion}}, @{n='Err';e={$_.Status.ErrorCode}}, CorrelationId | Export-Csv "ir-<ticket>-signins.csv" -NoTypeInformation
```
```bash
curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<login>" > ir-<ticket>-okta-user.json
curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/factors" > ir-<ticket>-okta-factors.json
```
Why: the attacker may add MFA methods or change data during containment; you need the before state for scoping and for the [postmortem](../../../shared/incident-postmortem.md).

### 2. Block sign-in ⚠️ (target: within 5 min of page; suggested default, tune to your environment)
```powershell
# If $u.OnPremisesSyncEnabled is True: disable in AD as well (Disable-ADAccount) or the next sync re-enables
Update-MgUser -UserId $u.Id -AccountEnabled:$false
```
```bash
curl -s -X POST -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/lifecycle/suspend"
```
Suspend in Okta (not deactivate): suspend blocks sign-in without deprovisioning every SCIM app, so the user's data and app accounts remain for investigation.

### 3. Revoke sessions and tokens ⚠️
```powershell
Revoke-MgUserSignInSession -UserId $u.Id
```
```bash
curl -s -X DELETE -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/sessions?oauthTokens=true"
```
Note: Entra revocation invalidates refresh tokens; access tokens already issued remain valid until expiry (typically 60-90 min) unless the app supports continuous access evaluation. That is why step 2 comes first.

### 4. Remove attacker persistence in the identity
1. MFA methods: compare the step 1 export against what the user says they own. Remove anything they do not recognise, and anything created in the incident window. ⚠️
   ```powershell
   Remove-MgUserAuthenticationMicrosoftAuthenticatorMethod -UserId $u.Id -MicrosoftAuthenticatorAuthenticationMethodId <method-id>
   Remove-MgUserAuthenticationPhoneMethod -UserId $u.Id -PhoneAuthenticationMethodId <method-id>
   Remove-MgUserAuthenticationFido2Method -UserId $u.Id -Fido2AuthenticationMethodId <method-id>
   ```
   ```bash
   curl -s -X DELETE -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/factors/<factor-id>"
   ```
2. OAuth consents granted by the user (illicit consent phishing):
   ```powershell
   Get-MgOauth2PermissionGrant -Filter "principalId eq '$($u.Id)'" | ForEach-Object { [pscustomobject]@{Id=$_.Id; App=(Get-MgServicePrincipal -ServicePrincipalId $_.ClientId).DisplayName; Scope=$_.Scope} }
   Remove-MgOauth2PermissionGrant -OAuth2PermissionGrantId <grant-id>   # ⚠️ only grants the user does not recognise
   ```
3. Mailbox rules (BEC): forwarding, delete, move-to-RSS-folder rules.
   ```powershell
   Get-MgUserMailFolderMessageRule -UserId $u.Id -MailFolderId inbox | Select-Object Id, DisplayName, IsEnabled, @{n='Actions';e={$_.Actions | ConvertTo-Json -Compress}}
   ```
   Hand rule removal and mailbox forwarding checks (`Get-Mailbox | fl ForwardingSmtpAddress`) to the messaging owner or SOC; record rule IDs in the ticket.
4. Devices the attacker registered or joined:
   ```powershell
   Get-MgUserRegisteredDevice -UserId $u.Id | ForEach-Object { Get-MgDevice -DeviceId $_.Id | Select-Object Id, DisplayName, OperatingSystem, RegistrationDateTime, TrustType }
   ```
   Disable unknown devices: `Update-MgDevice -DeviceId <device-object-id> -AccountEnabled:$false` ⚠️
5. Objects the user owns or created during the window (apps, service principal secrets, groups):
   ```powershell
   Get-MgAuditLogDirectoryAudit -Filter "initiatedBy/user/id eq '$($u.Id)' and activityDateTime ge <incident-start-iso>" -All | Select-Object ActivityDateTime, ActivityDisplayName, @{n='Target';e={$_.TargetResources[0].DisplayName}}
   ```
   Any "Add service principal credentials", "Update application", "Add member to role", "Consent to application" in the window: escalate scope to step 6.

### 5. Cloud and SaaS
AWS (if the user had an IAM user or console password in any account):
```bash
aws iam list-access-keys --user-name <name>
aws iam get-access-key-last-used --access-key-id <key-id>
aws iam update-access-key --user-name <name> --access-key-id <key-id> --status Inactive   # ⚠️
aws iam attach-user-policy --user-name <name> --policy-arn arn:aws:iam::aws:policy/AWSDenyAll   # ⚠️ blocks everything including console
```
If the user assumed roles via Identity Center or SAML, existing role sessions survive IdP disable until they expire. Revoke sessions on each role the user used (from CloudTrail) by denying tokens issued before now ⚠️:
```bash
cat > revoke.json <<'EOF'
{"Version":"2012-10-17","Statement":[{"Effect":"Deny","Action":"*","Resource":"*","Condition":{"DateLessThan":{"aws:TokenIssueTime":"<now-iso8601-utc>"}}}]}
EOF
aws iam put-role-policy --role-name <role-name> --policy-name RevokeOlderSessions --policy-document file://revoke.json
```
For Identity Center permission sets, the role name is `AWSReservedSSO_<permission-set>_<suffix>` in each account. This affects every session on that role, not only the attacker's; tell the role's other users to sign in again.

Azure: sessions to ARM follow Entra token revocation. Check what the identity did:
```bash
az monitor activity-log list --caller <upn> --start-time <incident-start-iso> --query "[].{time:eventTimestamp,op:operationName.value,status:status.value,resource:resourceId}" -o table
```
SaaS with local accounts: from the [catalogue](../templates/role-entitlement-catalogue.md), ticket each owner to disable the local account and kill sessions.

### 6. Widen scope if the target was privileged
If the user held T0/T1 or step 4.5 found changes:
1. List all role assignments and PIM activations in the window; remove anything not pre-existing.
2. List app registrations and service principals with credentials added in the window (`Get-MgAuditLogDirectoryAudit -All -Filter "startswith(activityDisplayName,'Update application') and activityDateTime ge <iso>"`, plus `activityDisplayName eq 'Add service principal credentials'`; the secrets activity name contains a dash character, so match on the prefix).
3. Check CA policy and authentication methods policy changes in the window.
4. Check federation settings (`Get-MgDomainFederationConfiguration -DomainId <domain>`) for any new or changed federated domain.
5. Okta: check system log for `user.account.privilege.grant`, `policy.lifecycle.update`, `system.idp.lifecycle.create`, `application.lifecycle.update` in the window.
6. Hand findings to the incident lead; this is now a tenant compromise.

### 7. Recover the user
Only after the incident lead agrees containment is complete.
1. Reset password ⚠️ (cloud-only users; synced users reset in AD):
   ```powershell
   Update-MgUser -UserId $u.Id -PasswordProfile @{ forceChangePasswordNextSignIn = $true; password = '<generated-random-temp>' }
   ```
2. Issue a one-time Temporary Access Pass for MFA re-registration, delivered by phone or in person after identity verification:
   ```powershell
   New-MgUserAuthenticationTemporaryAccessPassMethod -UserId $u.Id -BodyParameter @{ lifetimeInMinutes = 60; isUsableOnce = $true }
   ```
3. Okta: reset factors then unsuspend and expire password ⚠️:
   ```bash
   curl -s -X POST -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/lifecycle/reset_factors"
   curl -s -X POST -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/lifecycle/unsuspend"
   curl -s -X POST -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/<okta-user-id>/lifecycle/expire_password"
   ```
4. Re-enable: `Update-MgUser -UserId $u.Id -AccountEnabled:$true`
5. Mark risk resolved: `Invoke-MgDismissRiskyUser -UserIds @($u.Id)` only after reset; if ID Protection already flagged it, the password reset may clear risk automatically.
6. Re-image or verify the user's device if malware (infostealer) was the source; a password reset on an infected device is wasted.

## Verification
- [ ] Sign-in logs show no successful sign-ins after the disable time, except the recovered user from a known device.
- [ ] Authentication methods list matches what the user owns.
- [ ] No OAuth grants, mailbox rules, devices, or app credentials remain from the incident window.
- [ ] AWS: CloudTrail shows no API calls by the user's sessions after the revoke time.
- [ ] Okta system log shows no `user.session.start` from attacker IPs after suspend.

## Rollback
- Wrong user disabled: `Update-MgUser -UserId <id> -AccountEnabled:$true`; Okta `lifecycle/unsuspend`. Revoked sessions cannot be restored; the user signs in again.
- Role session revocation policy: remove after the incident window has passed the max session duration: `aws iam delete-role-policy --role-name <role-name> --policy-name RevokeOlderSessions`.
- AWSDenyAll: `aws iam detach-user-policy --user-name <name> --policy-arn arn:aws:iam::aws:policy/AWSDenyAll`.

## Evidence to keep
- Step 1 exports (auth methods, sign-ins, Okta user and factors).
- Timeline: page time, disable time, revoke time, each persistence item removed with timestamp.
- Audit log entries proving each containment action.
- Final scope statement: systems checked and result for each.
- Feed into the [incident postmortem](../../../shared/incident-postmortem.md) and the revoke-to-contain metric.
