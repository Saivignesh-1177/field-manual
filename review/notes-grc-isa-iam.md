# Review notes: grc-analyst, information-security-analyst, iam-engineer

Reviewer pass dated 2026-12-07. Scope: roles/grc-analyst, roles/information-security-analyst, roles/iam-engineer only. No git commits made.

## HIPAA status statement (date checked 2026-12-07)

The HIPAA Security Rule in force is 45 CFR Part 164 Subpart C as currently codified. The January 2025 NPRM "HIPAA Security Rule To Strengthen the Cybersecurity of Electronic Protected Health Information" (90 FR 898, 2025-01-06, RIN 0945-AA22) has NOT been published as a final rule. The Unified Agenda lists it as a Long-Term Action with final action 07/2027. A Federal Register search of HHS documents returned no Security Rule final rule (most recent HIPAA final rule found was the Privacy Rule rule of 2026-11-19, which does not change Subpart C).
This statement, with "status as of 2026-12-07", is now in grc-analyst/README.md (below the sources table) and in the version notes of grc-analyst/templates/control-crosswalk.md.
Sources: https://www.reginfo.gov/public/do/eAgendaViewRule?pubId=202510&RIN=0945-AA22 · https://www.federalregister.gov (API search, HHS, "HIPAA Security Rule") · https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164/subpart-C

45 CFR 164.314(a) (business associate contracts): fixed. It stays on row G21 (security clauses in supplier contracts), where it belongs. I removed it from row G20 (assessment before onboarding), which keeps 164.308(b)(1).

## Queue items

| Item | Result | Notes | Source |
|---|---|---|---|
| Crosswalk NIST PL-2 (G9, G24, N6) | fixed | G9/G24 now "PL-2 (partial, see note)". I reworded the note: PL-2 requires the security plan to give an overview of security and privacy requirements. N6 kept. | https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final |
| ISO 27001:2022 8.9 / 8.16 for integrity (D9, L9) | verified | Already marked partial, with a note. 8.16 for login monitoring and log review is correct. | https://www.iso.org/standard/27001 |
| SOC 2 CC4.1, CC5.1, CC6.1, CC7.1 | verified | CC5.1 points of focus include segregation of duties. CC6.1 includes the information asset inventory. CC7.1 covers config and vulnerability detection. CC4.1 covers monitoring and separate evaluations. | https://www.aicpa-cima.com/resources/download/2017-trust-services-criteria-with-revised-points-of-focus-2022 |
| PCI 12.4.1 / 12.4.2 | fixed (G9), verified (G2, G7) | 12.4.1 is the executive responsibility and PCI DSS compliance programme charter (service providers). I removed it from G9 (legal obligations) and set G9 to n/a with a reason. 12.4.2 is the quarterly check that personnel follow policy (service providers), so G7 is fine. | https://www.pcisecuritystandards.org/document_library/ (PCI DSS v4.0.1) |
| PCI 10.7.2 vs 10.7.1 | verified + fixed | 10.7.1 was the service-provider-only requirement, superseded by 10.7.2 from 2025-03-31. 10.7.2 (detect critical control failures, all entities) is correct for R6. I added 10.7.3 (respond to failures). | PCI DSS v4.0.1 |
| PCI 7.2.2, 7.2.3, 7.2.4 | verified | 7.2.2: least privilege by job function. 7.2.3: privileges approved. 7.2.4: review at least every six months. Usage matches. | PCI DSS v4.0.1 |
| PCI 8.2.5, 8.2.6 | verified | 8.2.5: terminated users revoked immediately. 8.2.6: inactive accounts removed or disabled within 90 days. | PCI DSS v4.0.1 |
| PCI 8.6.1-8.6.3 | verified | 8.6.1: interactive use of system and application accounts. 8.6.2: no hard-coded passwords. 8.6.3: passwords protected and changed per a targeted risk analysis. | PCI DSS v4.0.1 |
| PCI 12.5.1 | verified | Inventory of in-scope system components. | PCI DSS v4.0.1 |
| PCI 12.6.1, 12.6.2, 12.6.3, 12.6.3.1 | verified | Programme, annual review, training at hire and annually, phishing and social engineering content. | PCI DSS v4.0.1 |
| PCI 12.10.2 | verified | Annual IR plan review and test. Correct for R9 and for shared/tabletop-exercise-kit.md. | PCI DSS v4.0.1 |
| CIS v8 1.1, 2.1, 5.3-5.6, 6.3-6.5 | verified + fixed | All IDs match their topics. 5.3 sets 45 days of inactivity, so the stale-accounts runbook now says so (the runbook uses 90 days, the PCI 8.2.6 limit). | https://www.cisecurity.org/controls/v8 |
| NIST AI RMF GOVERN 2 | fixed | Changed to GOVERN 2.2 (AI risk management training), which matches the "awareness content" use. | https://www.nist.gov/itl/ai-risk-management-framework |
| CSF 2.0 GV.OV | n/a | Not used in these three folders. | |
| SP 800-63-4 links | fixed | SP 800-63B-4 is final (CSRC: July 2025). The IAM README link was labelled "800-63B" but pointed at the suite page. It now names the suite and adds the CSRC 800-63B-4 link. I also updated the mfa-rollout anchor. | https://csrc.nist.gov/pubs/sp/800/63/b/4/final · https://pages.nist.gov/800-63-4/ |
| passKeyDeviceBound vs fido2 | verified + fixed | Neither file uses this as an authentication-strength combination value. mfa-rollout uses it in userRegistrationDetails.methodsRegistered, where `passKeyDeviceBound` is a documented value. I added `passKeyDeviceBoundAuthenticator`. Note: authentication-strength combinations use `fido2`, and there is no passKeyDeviceBound combination value. | https://learn.microsoft.com/en-us/graph/api/resources/userregistrationdetails?view=graph-rest-1.0 · https://learn.microsoft.com/en-us/graph/api/resources/authenticationstrengths-overview?view=graph-rest-1.0 |
| /beta/reports/servicePrincipalSignInActivities | verified + fixed | Beta only, global cloud only. Needs AuditLog.Read.All; delegated, it also needs the Reports Reader, Security Reader or Security Administrator role. I added the paging note, a select of lastSignInActivity, and the Get-MgBetaReportServicePrincipalSignInActivity alternative. | https://learn.microsoft.com/en-us/graph/api/reportroot-list-serviceprincipalsigninactivities?view=graph-rest-beta |
| Update-MgUser -OnPremisesExtensionAttributes | verified | The parameter exists (UpdateExpanded set, hashtable). The cloud-only caveat was already there; I clarified it. | https://learn.microsoft.com/en-us/powershell/module/microsoft.graph.users/update-mguser?view=graph-powershell-1.0 |
| Okta OIDC app create body | fixed | The shape (name oidc_client, signOnMode OPENID_CONNECT, credentials.oauthClient.token_endpoint_auth_method, settings.oauthClient) matches. With private_key_jwt, the API needs the JWKS at create time, so I added `settings.oauthClient.jwks` with a public-JWK placeholder and a note. | https://developer.okta.com/docs/guides/implement-oauth-for-okta-serviceapp/main/ · https://developer.okta.com/docs/api/openapi/okta-management/management/tag/Application/ |
| Template 8adf8e6e-67b2-4cf2-a259-e3dc5476c621 | verified | This is the non-gallery template ID for the global cloud. I added a note that US Government and 21Vianet use different IDs. | https://learn.microsoft.com/en-us/graph/api/applicationtemplate-instantiate?view=graph-rest-1.0 |
| Role template 62e90394-69f5-4237-9190-012177145e10 | verified | Global Administrator template ID. Built-in roleDefinitionId equals the template ID. | https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/permissions-reference |
| GNU date -d | fixed | Labelled GNU, with the macOS/BSD alternative `date -u -v-90d ...` on a comment line above the pipeline. | GNU coreutils / BSD date man pages |
| Lock-MgDeviceManagementManagedDeviceRemote | verified + fixed | Microsoft.Graph.DeviceManagement, -ManagedDeviceId, needs DeviceManagementManagedDevices.PrivilegedOperations.All. I added a preview line (Get by ID) before the action in the cheatsheet. | https://learn.microsoft.com/powershell/module/microsoft.graph.devicemanagement/lock-mgdevicemanagementmanageddeviceremote |
| Clear-MgDeviceManagementManagedDevice | verified | Listed in the Microsoft.Graph.DeviceManagement module as "Wipe a device". | https://learn.microsoft.com/en-us/powershell/module/Microsoft.Graph.DeviceManagement |
| New-ComplianceSearchAction -Purge -PurgeType SoftDelete | verified + fixed | Cmdlet and values are valid. Fixed the phishing runbook verification: a re-run content search still counts soft-deleted items in Recoverable Items. Verification now uses the purge action status plus EmailEvents / Threat Explorer delivery location. | https://learn.microsoft.com/en-us/purview/ediscovery-search-for-and-delete-email-messages |
| New-TenantAllowBlockListItems | verified + fixed | -ListType Sender/Url, -Block, -Entries, -ExpirationDate are valid. I added a Get-TenantAllowBlockListItems preview line before the block. | https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/new-tenantallowblocklistitems |
| employeeLeaveDateTime | fixed | Added the requirements. Read: User-LifeCycleInfo.Read.All plus, delegated, Lifecycle Workflows Administrator or Global Reader. Write: User-LifeCycleInfo.ReadWrite.All plus Global Administrator (delegated). Lifecycle Workflows need an Entra ID Governance licence. | https://learn.microsoft.com/en-us/graph/tutorial-lifecycle-workflows-set-employeeleavedatetime |
| Get-MessageTraceV2 | verified + fixed | Parameters are valid. Added the limits: 90 days searchable, max 10 days per query, 1000 results by default, up to 5000 with -ResultSize. | https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/get-messagetracev2?view=exchange-ps |
| aws artifact list-reports | verified + fixed | Exists in CLI v2, paginated, output key `reports`. Added a --query, get-report-metadata, and the terms note for get-term-for-report / get-report. Removed "if the CLI call is not available". | https://docs.aws.amazon.com/cli/latest/reference/artifact/list-reports.html |
| AuditLogs Role.DisplayName KQL | verified + fixed | For "Add member to role", the role name is in TargetResources[0].modifiedProperties (displayName "Role.DisplayName"), and newValue is a quoted string. The GRC cheatsheet now trims the quotes. The IAM cheatsheet used a fragile `modifiedProperties[1]` index; it now uses the same mv-apply. | https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/auditlogs |
| gh api orgs/<org>/members?filter=2fa_disabled | verified | Valid values: 2fa_disabled, 2fa_insecure, all. Only org owners can use them; the note says so. | https://docs.github.com/en/rest/orgs/members?apiVersion=2022-11-28#list-organization-members |

## Extra issues fixed (count: 31)

1. KQL type bug: `ResultType == 0` (int) against the string column, fixed to `"0"` in the GRC cheatsheet, IAM cheatsheet and mfa-rollout (x2). Also `ResultType in (50074, ...)` changed to string literals.
2. The IAM cheatsheet query "role assignments made outside PIM" did not exclude PIM. It now excludes InitiatedBy.app.displayName "MS-PIM" and uses mv-apply for the role name.
3. IAM cheatsheet: `aws accessanalyzer list-findings` changed to `list-findings-v2` (unused-access findings), matching the stale runbook.
4. IAM cheatsheet: credential report sleep increased from 5 to 10 s.
5. break-glass: `TargetResources has_any` on a dynamic column changed to `tostring(TargetResources) has_any`.
6. compromised-account: the Graph filter on the activity name "Update application - Certificates and secrets management" would not match, because the real name uses a dash character the style bans. Changed to a `startswith(activityDisplayName,'Update application')` filter plus "Add service principal credentials".
7. suspicious-login: `Get-InboxRule | Export-Clixml` was missing -Mailbox and an output path. Fixed.
8. framework-gap-assessment: "Azure Defender for Cloud" corrected to "Microsoft Defender for Cloud".
9. G9 PCI mapping corrected (see the queue table) and G20 HIPAA 164.314(a) removed (contract row G21 keeps it).
10. Crosswalk R6: added PCI 10.7.3.
11. Placeholder emails changed to the contoso.example style: access-request-approval (4: user@, manager@, platform-lead@, iam-oncall@contoso.example) and phishing-triage-record (1). Break-glass `<tenant>.onmicrosoft.com` kept.
12. Suggested-default labels added ("suggested default, tune to your environment"):
    - GRC: cheatsheet risk bands and sample sizes, README metrics, audit-kickoff ERL turnaround, quarterly-access-review timings and thresholds, annual-policy-review consult window, risk-register bands, poam due dates, vendor re-review, policy-template example timings.
    - ISA: cheatsheet hygiene and decisions sections, README metrics, phishing-report SLAs and thresholds, lost-device SLA and wipe wait, user-offboarding SLAs and windows (with the PCI 8.2.5 note), suspicious-login SLA, awareness-plan sections 4-5, asset-inventory rules and reconciliation.
    - IAM: cheatsheet decisions, README metrics, stale-account thresholds (the PCI 90-day limit kept as mandated), mfa-rollout ring gates, break-glass quarterly test, compromised-account 5-minute target.
    - Regulatory numbers kept and cited: PCI 7.2.4 six months, PCI 8.2.6 90 days, PCI 8.2.5 immediate, HIPAA 6-year retention under 164.316(b)(2)(i).

Style: no em/en dashes or banned words in the three folders. No personal names or employers found. All relative markdown links resolve (scripted check).

## Uncertain items (worth a second look)

- IAM cheatsheet PIM filter: excluding `InitiatedBy.app.displayName == "MS-PIM"` is based on observed log behaviour and community Sentinel rules, not a Microsoft schema statement. Some tenants also log "Add member to role outside of PIM (permanent)" under the PIM service; the exact operation-name set was not confirmed in official docs.
- Okta `settings.oauthClient.jwks` at create time for private_key_jwt: I confirmed from the Okta guide that the JWKS is needed when creating through the API. I could not load the full createApplication schema page to confirm the field path, and whether `jwks_uri` is accepted through the API is unconfirmed.
- az role assignment `principalType=='Unknown'` for deleted principals: not verified (the query also matches an empty principalName, so it still works as a filter).
- Clear-MgDeviceManagementManagedDevice: confirmed from the module index only (the cmdlet page returned 404 under the .actions path).
- AuditLogs `Role.DisplayName` newValue quoting: trim() is harmless if the value has no quotes.

## shared/ issues spotted

None found. A quick skim of shared/ control IDs (tabletop-exercise-kit PCI 12.10.2, HIPAA 164.308(a)) showed correct usage.
