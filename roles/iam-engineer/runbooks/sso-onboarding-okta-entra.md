# Runbook: SSO onboarding (Okta or Entra ID)

Purpose: connect a new application to the IdP with SAML or OIDC, group-based assignment, SCIM provisioning where available, and local login disabled.
Use when: a team buys or builds an app that users will sign in to, or an existing app with local accounts is being moved to SSO.

Owner: IAM engineering. App owner: the business or engineering team that owns the app. Anchors: NIST SP 800-53 AC-2, IA-2, IA-8, IA-5(2); ISO/IEC 27001:2022 A.5.16, A.5.17, A.8.5; SOC 2 CC6.1, CC6.2.

---

## Trigger
- SSO onboarding request linked to an approved purchase or [project security review](../../../shared/project-security-review.md).

## Preconditions (intake checklist)

| Question | Answer needed before build |
|---|---|
| Protocol supported | SAML 2.0 / OIDC / both. Prefer OIDC for new custom apps; SAML for most SaaS |
| SCIM supported? | Yes / No. If no, leavers need a manual step: record "local account possible = Y" in the [catalogue](../templates/role-entitlement-catalogue.md) |
| Can local password login be disabled for all users except a vendor break-glass? | Must be yes, or exception |
| App roles needed | List them; map each to a catalogue entitlement and group |
| Data class | Drives CA policy (Restricted = compliant device required) |
| Owner team and approver for access requests | Named team |
| Sign-in URL, ACS/redirect URLs, entity ID, NameID format | From vendor docs or the app team |
| Who is in scope (pilot group, then all) | Groups |

## Steps: Entra ID

1. Create the enterprise app. Gallery app if one exists (pre-configured claims and SCIM):
   ```powershell
   Connect-MgGraph -Scopes "Application.ReadWrite.All","AppRoleAssignment.ReadWrite.All","Policy.Read.All"
   Get-MgApplicationTemplate -Filter "displayName eq '<vendor app name>'" | Select-Object Id, DisplayName
   Invoke-MgInstantiateApplicationTemplate -ApplicationTemplateId <template-id> -BodyParameter @{ displayName = "<app-name>" }
   ```
   Non-gallery custom app (SAML or password SSO): instantiate the non-gallery template `8adf8e6e-67b2-4cf2-a259-e3dc5476c621` (global cloud; US Government and 21Vianet use different IDs), or register an OIDC app:
   ```bash
   az ad app create --display-name "<app-name>" --web-redirect-uris "https://<app-host>/auth/callback" --sign-in-audience AzureADMyOrg
   ```
2. Require assignment so only assigned groups can sign in:
   ```powershell
   $sp = Get-MgServicePrincipal -Filter "displayName eq '<app-name>'"
   Update-MgServicePrincipal -ServicePrincipalId $sp.Id -AppRoleAssignmentRequired:$true
   ```
3. Configure SAML (if SAML):
   ```powershell
   Update-MgServicePrincipal -ServicePrincipalId $sp.Id -PreferredSingleSignOnMode "saml"
   $app = Get-MgApplication -Filter "appId eq '$($sp.AppId)'"
   Update-MgApplication -ApplicationId $app.Id -IdentifierUris @("<entity-id>") -Web @{ RedirectUris = @("<acs-url>") }
   Add-MgServicePrincipalTokenSigningCertificate -ServicePrincipalId $sp.Id -BodyParameter @{ displayName = "CN=<app-name>"; endDateTime = (Get-Date).AddYears(2).ToString("o") }
   ```
   Set claims (NameID = `user.userprincipalname` or immutable `user.objectid` if the app supports it; avoid email if it can change). Download federation metadata from the portal or `https://login.microsoftonline.com/<tenant>/federationmetadata/2007-06/federationmetadata.xml?appid=<app-id>` and send to the app owner.
4. OIDC (if OIDC): use authorization code with PKCE; no implicit grant; client authentication by certificate or federated credential, not client secret where the app allows it. Restrict `groups` claim to assigned groups only.
5. Assign groups (one group per app role from the catalogue) ⚠️:
   ```powershell
   $sp.AppRoles | Select-Object Id, DisplayName, Value
   New-MgGroupAppRoleAssignment -GroupId <group-id> -BodyParameter @{ principalId = "<group-id>"; resourceId = $sp.Id; appRoleId = "<app-role-id>" }
   ```
6. Provisioning: in the portal, Enterprise app > Provisioning > Automatic, enter tenant URL and token from the vendor, map attributes, scope = assigned users and groups. Start with a pilot group; use "Provision on demand" for one user first.
7. Conditional access: the baseline applies automatically (All resources). Add app-specific policy if data class needs it (e.g. compliant device for Restricted).
8. Turn off "visible to users" if the app should only launch from its own URL; otherwise leave in My Apps.

## Steps: Okta

1. Find the integration in the Okta Integration Network (OIN) via Admin console > Applications > Browse App Catalog. For custom apps, create via API:
   ```bash
   curl -s -X POST -H "Authorization: SSWS $OKTA_TOKEN" -H "Content-Type: application/json" "$OKTA/api/v1/apps" -d '{
     "name": "oidc_client",
     "label": "<app-name>",
     "signOnMode": "OPENID_CONNECT",
     "credentials": { "oauthClient": { "token_endpoint_auth_method": "private_key_jwt" } },
     "settings": { "oauthClient": {
       "redirect_uris": ["https://<app-host>/auth/callback"],
       "response_types": ["code"],
       "grant_types": ["authorization_code"],
       "application_type": "web",
       "jwks": { "keys": [ <app-public-jwk> ] } } }
   }'
   ```
   With `private_key_jwt` the app's public key (JWKS) must be in the request body when the client is created through the API; replace `<app-public-jwk>` with the public JWK object (kty, kid, n, e for RSA). Never send the private key. For custom SAML apps, use the Admin console App Integration Wizard (clearer than the raw API for attribute statements).
2. Read back and fetch SAML metadata for the vendor:
   ```bash
   curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/apps?q=<app-name>" | jq '.[] | {id,label,status,signOnMode}'
   curl -s -H "Authorization: SSWS $OKTA_TOKEN" -H "Accept: application/xml" "$OKTA/api/v1/apps/<app-id>/sso/saml/metadata"
   ```
3. Assign groups ⚠️:
   ```bash
   curl -s -X PUT -H "Authorization: SSWS $OKTA_TOKEN" -H "Content-Type: application/json" "$OKTA/api/v1/apps/<app-id>/groups/<group-id>" -d '{}'
   curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/apps/<app-id>/groups" | jq '.[].id'
   ```
4. App sign-on (authentication) policy: assign the standard policy for the data class; Restricted apps get the policy requiring phishing-resistant authenticator and managed device.
5. Provisioning: enable SCIM in the app's Provisioning tab, test API credentials, enable Create, Update, Deactivate. Push groups if the app uses group-based roles.

## Steps: both

1. Pilot: 3-5 users from the app team test sign-in, role mapping, and (if SCIM) create/update/deactivate. Test deactivate on a test user: they must lose access in the app.
2. Vendor side: enable SSO enforcement, disable password login for everyone except one vendor-side break-glass admin (credential in the vault, owner = app team).
3. Migrate existing local users: match by email/UPN; delete local accounts not matched to a current employee.
4. Widen assignment from pilot to production groups.
5. Update the [catalogue](../templates/role-entitlement-catalogue.md): entitlements, groups, provisioning method, local account flag.
6. Calendar the signing certificate expiry (60 days ahead) in the expiring-secrets check.

## Verification
- [ ] Unassigned user gets an access denied at the IdP (test with a non-member account).
- [ ] Assigned user lands in the right app role.
- [ ] Local password login rejected for a normal user.
- [ ] SCIM deactivate removes or disables the user in the app within the sync interval (Entra ~40 min cycle; Okta near real time).
- [ ] Sign-ins visible in IdP logs and SIEM.
- [ ] Signing certificate expiry recorded.

## Rollback
- Vendor side: re-enable password login (keep the break-glass vendor admin for this case).
- Entra: remove group assignments `Remove-MgGroupAppRoleAssignment -GroupId <group-id> -AppRoleAssignmentId <assignment-id>` ⚠️, or set `AppRoleAssignmentRequired` false only for troubleshooting (never in production long-term).
- Okta: `curl -X DELETE "$OKTA/api/v1/apps/<app-id>/groups/<group-id>"` ⚠️ to unassign; `POST /api/v1/apps/<app-id>/lifecycle/deactivate` to stop all sign-ins.
- SCIM misbehaving (bulk deprovision risk): pause provisioning in the portal immediately; Entra also quarantines jobs with high failure rates; enable "accidental deletions prevention" threshold before first full sync.

## Evidence to keep
- Intake checklist with answers.
- App configuration export (Entra: `Get-MgServicePrincipal -ServicePrincipalId <id> | ConvertTo-Json -Depth 5`; Okta: `GET /api/v1/apps/<app-id>`).
- Pilot test results including the SCIM deactivate test.
- Vendor confirmation that password login is disabled.
- Catalogue update commit.
