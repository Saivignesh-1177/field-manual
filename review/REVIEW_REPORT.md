# Field Manual technical review report

Date of review: 2026-12-07. Scope: 173 markdown files under roles/ (14 role folders) and shared/ (13 files). Nothing was committed. Nothing was run against a live tenant or account; checks were made against official docs and live feeds.

## Summary
| Area | Result |
|---|---|
| Review queue (.review-queue.md) | Every item resolved (verified, fixed or removed). Per-item results with source URLs are in the sections below. |
| Cheatsheets | All 14 checked in full. |
| Runbooks | Every runbook in the security roles was checked in full. In cloud, devops, SRE and k8s, 3 or 4 runbooks per role were checked in full; the rest had their commands checked. Destructive steps now carry ⚠️ and a preview or dry-run form where one exists. |
| ATT&CK / ATLAS IDs | ATT&CK: every ID matches its name, 0 changes. ATLAS: 3 outdated names corrected (AML.T0010, AML.T0011.000, AML.T0018). |
| Extra issues fixed (beyond queue) | detection/soc/ir/vuln 24; grc/isa/iam 31; cloud-sec/ai-sec/sec-eng 27; cloud/devops/sre/k8s 17; shared 12 |
| "Suggested default, tune to your environment" labels | 87 occurrences across roles/ and shared/ |
| Placeholder emails | All on contoso.example. The only other domain is `<tenant>.onmicrosoft.com` for break-glass and admin accounts; it is kept on purpose because the technical guidance is to use the tenant's initial domain. |
| Style grep (em/en dashes, banned words as whole words) | 0 hits. "ModelVersion" matches "delve" only as a substring; it is a false positive. |
| Relative markdown links | 0 broken. 9 broken `../<role>/` links in soc-analyst and vulnerability-management-engineer runbooks were fixed to `../../<role>/`. |
| HIPAA Security Rule | Checked 2026-12-07. **In force:** 45 CFR Part 164 Subpart C, as currently written. **The Jan 2025 NPRM** (90 FR 898, RIN 0945-AA22) **is not final:** the Unified Agenda lists it as a long-term action with final action targeted for 07/2027. This is stated in grc-analyst/README.md and in templates/control-crosswalk.md. Sources: https://www.reginfo.gov/public/do/eAgendaViewRule?pubId=202510&RIN=0945-AA22 and https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164/subpart-C |

## shared/ (reviewed directly)
- **zones.md legend:** changed from O/C/K to O = owns, C = contributes, I = informed or consulted, matching the handbooks. It now notes that handbook RACI tables use a separate R/A/C/I scheme. "Invite every K role" became "every I role".
- **zones.md matrix:** now has exactly the 14 roles/ folders. Removed roles that have no folder: network-security-engineer, appsec-engineer, devsecops-engineer, security-architect. Added vulnerability-management-engineer and security-engineer. Owners are now:
  - Identity: iam-engineer
  - Network: cloud-engineer (its handbook has A/R for network design)
  - Data: cloud-security-engineer (holds the key management and data perimeter duties)
  - Workload: cloud-security-engineer
  - Detection & Response: detection-engineer
  - Governance: grc-analyst
  - Delivery: devops-engineer
  - AI Systems: ai-security-engineer
  
  A mapping note explains where the removed roles' duties now land and that cloud-security-engineer holds two O cells.
- **Removed role names elsewhere in shared/ (8 references):** replaced in change-request, decision-record, incident-postmortem (3), kpi-kri-dashboard, project-security-review and threat-model. Also replaced "security architect" in shared/README.md and "DevSecOps on-call" in the postmortem.
- **kpi-kri-dashboard:** owner of M4 and M5 (vuln SLA metrics) changed from cloud-security-engineer to vulnerability-management-engineer.
- **Default labels added (6 files):** kpi-kri-dashboard, security-exception, change-request, project-security-review, tabletop-exercise-kit, incident-postmortem. The raci-matrix escalation day counts were labelled too.
- **Commands and control IDs checked, correct:**
  - `aws ec2 revoke-security-group-ingress --security-group-rule-ids`, including `--dry-run`
  - ISO 27001:2022 5.8, 5.17, 5.24, 5.30, 8.2, 8.5, 8.25, 8.27, 8.32
  - SOC 2 CC3.2, CC6.1, CC7.4, CC7.5, CC8.1
  - PCI DSS 12.10.2
  - HIPAA 164.308(a)(7)(ii)(D)
  - NIST CSF 2.0 GV.OV
  - NIST 800-53 IR-3, CP-4, PM-6, CA-7
- **Placeholder emails standardized before the role reviews (13 occurrences):** j.doe@example.com, a.lee@example.com, sender@example.net and svc-loadtest@example.com were changed to the contoso.example form.

## Still uncertain (consolidated)
1. Defender for Cloud plan name `AI` is backed only by the ARM pricings resource and third-party guides. Confirm with `az security pricing list`.
2. `az security pricing list --query "value[]..."` assumes the output is wrapped in `value`. Older az versions return a plain list.
3. `-WhatIf` on newer Exchange Online module cmdlets (`Disable-InboxRule`, `Set-Mailbox`) is documented but should be tested in a lab tenant.
4. The Resource Graph CVE match uses `properties contains`, which can over-match on IDs that share a prefix.
5. The KEV CSV schema (now 12 columns, including `forensicTriage`; header confirmed live 2026-12-07) will drift. The cheatsheet says to recheck it.
6. IAM "role assigned outside PIM" excludes the MS-PIM initiator. That pattern comes from community rules, not a schema doc.
7. The Okta OIDC create body path for `settings.oauthClient.jwks` could not be confirmed against the full reference page.
8. Azure deleted principals showing `principalType == 'Unknown'` is not confirmed. The query also matches an empty name, so it still works.
9. `Clear-MgDeviceManagementManagedDevice` is confirmed from the module index only; its own page returned 404.
10. Checked from memory, not re-fetched this session:
    - az keyvault certificate create: whether the create call rejects `id`/`attributes` in a policy (the fix strips them, so it works either way)
    - `az dataprotection backup-instance list`
    - K8s 1.33 Endpoints deprecation and native sidecars GA
    - Helm 4 renaming `--atomic` to `--rollback-on-failure`
    - Terraform S3 `use_lockfile` GA in 1.11
    - inspector2 `batch-get-account-status`
11. CIS AWS Foundations IDs in the cloud-engineer cheatsheet (1.4, 1.5, 5.2, 5.6) match v3.0. Later benchmark versions renumber.
12. `gcloud beta quotas preferences create` may now be GA (already hedged in the text).
13. `actions/checkout` is now pinned as `<tag>` in the security-engineer content; the person pinning it must fill in the current major version.
14. Two ISO 42001 mappings are loose but use valid IDs: LLM02 to A.7.5 and LLM09 to A.6.2.6.
15. The garak `--spec` form needs garak 0.16 or later; the older `--probes` form is kept in a comment.

---

# Per-group detail


## Technical review notes: detection-engineer, soc-analyst, incident-responder, vulnerability-management-engineer

Reviewed 2026-12-07. Scope: all 4 cheatsheets, every runbook in all 4 folders (18), KQL blocks in templates, ATT&CK IDs across all files, links, style.

## 1. Queue items

| Item | Result | Source |
|---|---|---|
| SentinelHealth Status values | fixed. Status values Success/Failure (plus Informational, Partial success by type) are right, but `SentinelResourceType == "Analytics Rule"` did not match the documented value `Analytics rule` (`==` is case sensitive). Changed to `=~ "Analytics rule"` in DE cheatsheet. `"Data connector"` in log-source-silent was already right. | https://learn.microsoft.com/en-us/azure/sentinel/health-table-reference |
| _LogOperation Category "Ingestion" | verified (columns TimeGenerated, Category, Operation, Level, Detail all exist) | https://learn.microsoft.com/en-us/azure/azure-monitor/logs/monitor-workspace |
| sigma-cli kusto + microsoft_xdr, splunk + splunk_windows | verified (plugin IDs `kusto`, `splunk`; pipeline IDs `microsoft_xdr`, `splunk_windows`) | https://github.com/AttackIQ/pySigma-backend-kusto , https://github.com/SigmaHQ/pySigma-backend-splunk (sigma/pipelines/splunk/__init__.py), https://github.com/SigmaHQ/pySigma-plugin-directory |
| az rest SecurityInsights api-version 2023-02-01 | fixed: updated to latest GA `2025-09-01` | https://learn.microsoft.com/en-us/rest/api/securityinsights/alert-rules/list |
| Athena CloudTrail column names | verified (lowercase eventtime string, useridentity.arn/type, eventsource, errorcode, requestparameters string with json_extract_scalar) | https://docs.aws.amazon.com/athena/latest/ug/create-cloudtrail-table.html |
| AADUserRiskEvents | verified (RiskEventType, RiskLevel, IpAddress, DetectionTimingType, UserPrincipalName) | https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/aaduserriskevents |
| EmailAttachmentInfo | verified (SHA256, RecipientEmailAddress, SenderFromAddress, FileName, NetworkMessageId) | https://learn.microsoft.com/en-us/defender-xdr/advanced-hunting-emailattachmentinfo-table |
| DeviceRegistryEvents | verified (RegistryKey, RegistryValueName, RegistryValueData) | https://learn.microsoft.com/en-us/defender-xdr/advanced-hunting-deviceregistryevents-table |
| OfficeActivity FileSyncDownloadedFull, AddedToSecureLink (also CompanyLinkCreated, AnonymousLinkCreated, SharingInvitationCreated) | verified | https://learn.microsoft.com/en-us/purview/audit-log-activities |
| DeviceFileEvents FileOriginUrl, InitiatingProcessAccountUpn | verified (FileOriginReferrerUrl too) | https://learn.microsoft.com/en-us/defender-xdr/advanced-hunting-devicefileevents-table |
| userReportedSuspiciousActivity | verified (risk detection type name) | https://learn.microsoft.com/en-us/entra/id-protection/concept-identity-protection-risks |
| Get-MessageTraceV2 | verified (-SenderAddress/-StartDate/-EndDate; 90 days back, 10 days per query). Added the 10-day limit note in IR cheatsheet and BEC runbook. | https://learn.microsoft.com/en-us/powershell/module/exchangepowershell/get-messagetracev2 |
| AKSAudit resource-specific columns | verified (Verb, User, RequestUri, SourceIps, ResponseStatus) | https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/aksaudit |
| gh repo edit --accept-visibility-change-consequences | verified | https://cli.github.com/manual/gh_repo_edit |
| secret-scanning alert PATCH state=resolved resolution=revoked | verified (also list `state` filter and `/locations` path) | https://docs.github.com/en/rest/secret-scanning/secret-scanning?apiVersion=2022-11-28 |
| AWSCompromisedKeyQuarantine version | fixed: text now names current `AWSCompromisedKeyQuarantineV3` (older accounts may show V2) and says not to detach until the key is deleted and the support case says so | https://docs.aws.amazon.com/aws-managed-policy/latest/reference/AWSCompromisedKeyQuarantineV3.html |
| KEV CSV column order | fixed: live header now has `forensicTriage` between knownRansomwareCampaignUse and notes; externaldata schema in VM cheatsheet was misaligned (notes/cwes shifted). Added the column and a dated recheck note. | https://www.cisa.gov/sites/default/files/csv/known_exploited_vulnerabilities.csv (header read 2026-12-07) |
| Resource Graph CVE lookup | verified (pattern): type `microsoft.security/assessments/subassessments`, `properties.status.code == 'Unhealthy'`, `properties.status.severity`, `properties.resourceDetails.id`. CVE path differs by sub-assessment type, so the existing `properties contains 'CVE-...'` match is kept on purpose. | https://learn.microsoft.com/en-us/azure/defender-for-cloud/resource-graph-samples , https://learn.microsoft.com/en-us/azure/defender-for-cloud/subassessment-rest-api |
| inspector2 exploitAvailable filter | verified (FilterCriteria.exploitAvailable, StringFilter, YES/NO) | https://docs.aws.amazon.com/inspector/v2/APIReference/API_FilterCriteria.html |
| list-coverage-statistics --group-by SCAN_STATUS_REASON | verified | https://docs.aws.amazon.com/cli/latest/reference/inspector2/list-coverage-statistics.html |
| batch-get-account-status --account-ids | verified (existing CLI command; not refetched) | https://docs.aws.amazon.com/cli/latest/reference/inspector2/batch-get-account-status.html |
| DeviceInfo.IsInternetFacing | verified (boolean) | https://learn.microsoft.com/en-us/defender-xdr/advanced-hunting-deviceinfo-table |

Also checked: Entra diagnosticSettings `api-version=2017-04-01` is the GA template version (https://learn.microsoft.com/en-us/azure/templates/microsoft.aadiam/diagnosticsettings), kept.

## 2. Other issues fixed (24)

1. DE cheatsheet: `gh pr list --search "path:detections/"`: GitHub search has no `path:` qualifier for PRs. Replaced with `gh pr list --json number,title,files --jq ...` filter on file paths.
2. SOC cheatsheet and impossible-travel runbook: `union SigninLogs, AADNonInteractiveUserSignInLogs` then `parse_json(LocationDetails)` fails because the union splits the string/dynamic column into `LocationDetails_string` / `LocationDetails_dynamic`. Now parses inside the non-interactive leg before the union (2 places).
3. endpoint-malware-alert runbook: `RemediationStatus` is not an AlertEvidence column. Removed it; points to the alert page or `AdditionalFields`.
4. Broken relative links (`../incident-responder/` etc. from inside runbooks/) fixed to `../../<role>/` in 4 files (9 links).
5. IR cheatsheet: added ⚠️ and a preview step to every containment command (update-access-key, attach AWSDenyAll, put-role-policy with list-role-policies preview, Update-MgUser with Get-MgUser preview, az ad user update with show preview, ec2 modify-instance-attribute `--dry-run`, kubectl apply/cordon `--dry-run=server`, Disable-InboxRule and Set-Mailbox `-WhatIf`).
6. cloud-account-compromise: ⚠️ on AWS user/role containment and Entra containment, prior-state preview; `--output json` added before redirecting lookup-events to a file.
7. leaked-credentials: ⚠️ and list-access-keys preview before deactivation; `git filter-repo --dry-run` added; untouched pre-rewrite copy of the mirror clone (the old rollback text referred to a copy that the steps never created).
8. BEC: ⚠️ on identity and mail-flow containment with `-WhatIf` guidance; MessageTraceV2 10-day window note.
9. compromised-kubernetes-workload: ⚠️ and `--dry-run=server` on the label removal; ⚠️ on cordon.
10. ransomware-first-hour: ⚠️ on account disable step; `Disable-ADAccount -WhatIf` preview.
11. SOC cheatsheet and cloud-privilege-escalation: `ActivityStatusValue =~ "Success"` aligned to `in~ ("Success", "Succeeded")` (2 places).
12. Personal-name placeholders (j.doe, a.lee, m.khan) in SOC templates replaced with user1/user2/user3.
13. "Suggested default, tune to your environment" labels added: DE cheatsheet notes, log-source-silent intervals, new-detection turnaround, noisy-rule thresholds and FP target, SOC cheatsheet thresholds, mass-download escalation volume, IR rename thresholds (cheatsheet and ransomware runbook), VM cheatsheet tiers/SLAs and 30-day review, KEV runbook SLAs, VM standard SLA and exception maximums, patch-window ring table, scan-coverage targets, and the metrics tables in all 4 READMEs.

ATT&CK: every ID in the 4 folders matches its name (T1078.004, T1110/.003, T1621, T1528, T1098/.001/.003, T1562.001/.008, T1580, T1087.004, T1530, T1567/.002, T1059/.001, T1204.002, T1490, T1486, T1021.002, T1003, T1114.003, T1564.008, T1534, T1552.001/.007, T1609, T1610, T1611, T1496, T1136.003, T1071/.004, T1566). No changes needed.

Style: no em/en dashes, no banned words, all emails are contoso.example.

## 3. Still uncertain

- `Disable-InboxRule -WhatIf` / `Set-Mailbox -WhatIf`: these cmdlets list WhatIf in their docs, but EXO V3 REST-backed cmdlets sometimes ignore it. Worth a test in a lab tenant.
- `az security pricing list --query "value[].[name,pricingTier]"`: assumes the output is wrapped in `value`; older az versions returned a bare list. Not changed.
- Resource Graph CVE match relies on `properties contains`, so it is a broad string match. It is fine for finding exposure but may over-match (for example a CVE ID that is a prefix of a longer ID).
- KEV CSV schema changes over time. The externaldata column list is correct as of 2026-12-07 only.


## Review notes: grc-analyst, information-security-analyst, iam-engineer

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


## Review notes: cloud-security-engineer, ai-security-engineer, security-engineer

Reviewed 2026-12-07. Scope: roles/cloud-security-engineer, roles/ai-security-engineer, roles/security-engineer. No commits made.

## Queue items

| Item | Result | Where | Source |
|---|---|---|---|
| garak `--model_type/--model_name` vs `--target_type/--target_name` | fixed. `--target_type/--target_name` are the documented flags (the old names are still accepted aliases). `--probes` is deprecated since v0.16 in favour of `--spec`. The line now reads `--target_type openai --target_name <model> --spec probes.promptinject,probes.dan,probes.leakreplay`, with the older `--probes` form in a comment. `--list_probes` verified. | ai cheatsheet s4 | https://reference.garak.ai/en/latest/cliref.html , https://github.com/NVIDIA/garak/blob/main/README.md , https://github.com/NVIDIA/garak/releases |
| gitleaks 8.19+ `git` / `dir`, `--pre-commit --staged` | verified. v8.19.0 deprecated `detect`/`protect`. The official pre-commit hook runs `gitleaks git --pre-commit --redact --staged --verbose`. | appsec cheatsheet s3, secret-committed-to-git | https://github.com/gitleaks/gitleaks/blob/master/README.md , https://raw.githubusercontent.com/gitleaks/gitleaks/master/.pre-commit-hooks.yaml |
| osv-scanner v2 `scan source -r .` | verified | appsec cheatsheet s2 | https://github.com/google/osv-scanner/blob/main/README.md |
| modelscan `-p` | verified (`-p` / `--path`) | ai cheatsheet, unsafe-pickle runbook | https://github.com/protectai/modelscan/blob/main/README.md |
| picklescan `--path` / `--huggingface` | verified | ai cheatsheet, unsafe-pickle runbook | https://github.com/mmaitre314/picklescan/blob/main/README.md |
| checkov CKV_AWS_20, CKV_AZURE_59 | verified. CKV_AWS_20 = S3 bucket ACL allows public READ. CKV_AZURE_59 = storage accounts disallow public access (`public_network_access_enabled` must be false). The cheatsheet comment ("S3 public ACL, storage public network") is correct. | cloud cheatsheet s5 | https://www.checkov.io/5.Policy%20Index/terraform.html , https://github.com/bridgecrewio/checkov/blob/main/checkov/terraform/checks/resource/azure/StorageAccountDisablePublicAccess.py |
| `aws securityhub update-organization-configuration` CENTRAL | verified. Matches the AWS CLI reference example exactly (`--no-auto-enable --organization-configuration '{"ConfigurationType":"CENTRAL"}'`). | cspm-onboarding B2 | https://docs.aws.amazon.com/cli/latest/reference/securityhub/update-organization-configuration.html |
| Defender pricing plan names `AI`, `CloudPosture` | verified. `CloudPosture` is in Microsoft docs. `AI` comes from third-party guides plus the ARM pricings resource, so a weaker source (see Uncertain). | cspm-onboarding A2 | https://learn.microsoft.com/en-us/azure/templates/microsoft.security/pricings , https://azure.github.io/PSRule.Rules.Azure/en/rules/Azure.Defender.Cspm |
| Sentinel `SecurityAlert` `AlertType startswith "AI."` | verified. Defender for AI services alert types are `AI.Azure_*` (for example `AI.Azure_Jailbreak.ContentFiltering.BlockedAttempt`). | ai cheatsheet s5 | https://learn.microsoft.com/en-us/azure/defender-for-cloud/alerts-ai-workloads |
| AWSCloudTrail `UserIdentityAccountId == "anonymous"` | verified. Unsigned S3 requests log `userIdentity.accountId = "anonymous"` (lowercase). | public-storage-exposure s5 | https://docs.aws.amazon.com/AmazonS3/latest/userguide/cloudtrail-request-identification.html , https://docs.aws.amazon.com/athena/latest/ug/query-examples-cloudtrail-logs.html |
| Bedrock invocation log fields `identity.arn`, `input.inputTokenCount`, `output.outputTokenCount` | verified (`modelId` too) | ai cheatsheet s5 | https://docs.aws.amazon.com/bedrock/latest/userguide/model-invocation-logging.html |
| ISO/IEC 42001 Annex A IDs | verified. Every ID used (A.2.2-A.2.4, A.4, A.6.2.3, A.6.2.4, A.6.2.6, A.7.2-A.7.6, A.9.2-A.9.4, A.10.2, A.10.3) exists with a fitting title. Fixed one loose citation in rag-data-flow ("A.7.4 context" for minimization became "A.7.2, A.7.4"). | ai cheatsheet s7, templates | https://riskprofs.com/iso-42001-annex-a-controls-list/ (secondary list; the standard itself is paywalled), https://www.iso.org/standard/81230.html |
| MITRE ATLAS AML.T0053, T0056, T0070 | verified. T0053 = AI Agent Tool Invocation, T0056 = Extract LLM System Prompt, T0070 = RAG Poisoning, and the mappings to LLM06/07/08 fit. Also checked T0010, T0011(.000), T0018, T0020, T0024, T0029, T0034, T0048, T0051(.000/.001), T0054, T0057. Fixed stale names in the unsafe-pickle runbook: "ML Supply Chain Compromise" became "AI Supply Chain Compromise", "unsafe ML artifacts" became AML.T0011.000 "Unsafe AI Artifacts", "Backdoor ML Model" became "Manipulate AI Model". | ai cheatsheet, unsafe-pickle runbook | https://github.com/mitre-atlas/atlas-data (dist/ATLAS.yaml, data v5.6.0) |

## Extra issues fixed: 27

Commands, queries and IDs (14):
1. ai cheatsheet: `huggingface-cli download` became `hf download` (huggingface-cli was removed in huggingface_hub v1.0). Source: https://huggingface.co/docs/huggingface_hub/concepts/migration
2. ai cheatsheet: added a note that the ATLAS names were checked against data v5.6 and the ISO IDs against the 2023 edition.
3. agent-tool-abuse: `lookup-events --max-results 200` (the API caps it at 50) became `--max-items 200`.
4. agent-tool-abuse: added preview commands before the ⚠️ AWSDenyAll attach and the SP disable (`list-attached-role-policies`, `Get-MgServicePrincipal`).
5. agent-tool-abuse: split two back-to-back KQL queries with a blank line so each runs on its own.
6. leaked-access-key: split three back-to-back KQL queries.
7. leaked-access-key: `InitiatedBy.app.appId ==` became `tostring(InitiatedBy.app.appId) ==` (dynamic compare).
8. leaked-access-key: the GuardDuty trigger `InstanceCredentialExfiltration.OutsideAWS` is for EC2 instance credentials, not leaked user keys. Replaced with `UnauthorizedAccess:IAMUser/MaliciousIPCaller` and the `*:IAMUser/AnomalousBehavior` findings.
9. overprivileged-role-cleanup: split two back-to-back KQL queries.
10. public-storage-exposure: the CloudTrail event filter used a non-existent `DeletePublicAccessBlock`. Replaced with `PutBucketPublicAccessBlock` (kept `DeleteBucketPublicAccessBlock`).
11. cspm-onboarding: corrected the regional delegation note. GuardDuty needs delegation per region. Security Hub CSPM needs it per region only under local configuration.
12. key-rotation: added `DisabledException` to the Decrypt failure signals after `disable-key`.
13. appsec cheatsheet: added a preview `gh api /repos/<owner>/<repo> --jq .security_and_analysis` before the ⚠️ PATCH.
14. prompt-injection-data-leak: the key regenerate step now carries ⚠️ and the instruction to move callers to the other key first.

Stale versions (2):
15. appsec cheatsheet and sast-dast-rollout: replaced the hard-coded `actions/checkout ... # v4` with `<tag>`.
16. sast-dast-rollout: `codeql-action/upload-sarif # v3` became `# v4`.

"Suggested default, tune to your environment" labels added (11 places): cloud cheatsheet decisions; cloud README metrics and failure modes; baseline-review thresholds; exception-request max duration; landing-zone rollout periods; overprivileged-role-cleanup day counts; leaked-access-key 90-day rotation; ai README metrics; appsec cheatsheet vuln SLA table; appsec README metrics; vulnerability-disclosure timeline targets; sast-dast-rollout TP cut-offs and phases.

Style checks: no em/en dashes, no banned words, no emails, and no personal names found. All relative markdown links and the two anchors (`#metrics`, `#vulnerability-priority-product-code-and-dependencies`) resolve.

Fully checked: all 3 cheatsheets. Runbooks checked: cloud 5/5, AI 3/3, appsec 3/3.

## Uncertain / for a second look
- Defender plan name `AI`: only third-party sources state it outright. Confirm with `az security pricing list` on a subscription that has Defender for AI services on.
- ISO/IEC 42001 titles come from a secondary list because the standard is paywalled. Two of the cheatsheet mappings fit loosely, though neither is a wrong ID: LLM02 to A.7.5 (data provenance) and LLM09 to A.6.2.6.
- garak `--spec` needs v0.16+. Teams pinned to older garak must use the `--probes` form given in the comment.
- `actions/checkout` major version left as `<tag>` on purpose. Set it to the current major when pinning.
- Templates (non-runbook) got a style and ID pass, not a line-by-line command check. They hold few commands.


## Review notes: cloud-engineer, devops-engineer, site-reliability-engineer, kubernetes-platform-engineer

Reviewed 2026-12-07. Scope: roles/cloud-engineer, roles/devops-engineer, roles/site-reliability-engineer, roles/kubernetes-platform-engineer. No commits made.

## 1. Queue items

| # | Item | Location | Result | Source |
|---|---|---|---|---|
| 1 | `az keyvault certificate create -p "$(... show --query policy)"` | cloud-engineer/runbooks/certificate-expiry.md step 4 | **fixed**. `-p` takes JSON or `@file`. The policy is now exported to `policy.json` with read-only `id` and `attributes` stripped (`jq 'del(.id, .attributes)'`), then passed as `-p @policy.json`. The docs do not say whether the extra fields get rejected, but stripping them is safe either way. | https://learn.microsoft.com/en-us/cli/azure/keyvault/certificate?view=azure-cli-latest |
| 2 | `az pipelines runs list --result failed` | devops-engineer/cheatsheet.md | **verified**. `--result` accepts canceled, failed, none, partiallySucceeded, succeeded. `--top` is valid. | https://learn.microsoft.com/en-us/cli/azure/pipelines/runs?view=azure-cli-latest |
| 3 | `gh api orgs/<org>/audit-log?phrase=hashed_token:<hash>` | devops-engineer/runbooks/rotate-ci-secret.md step 6 | **fixed**. The phrase has to be `hashed_token:"<hash>"` with the hash in quotes. The hash is base64(SHA-256(token)) and must be URL-encoded (`+`, `/`, `=`). The URL is now single-quoted so the shell does not glob `?`. The hash command is included and the Enterprise Cloud note is kept. | https://docs.github.com/en/organizations/keeping-your-organization-secure/managing-security-settings-for-your-organization/identifying-audit-log-events-performed-by-an-access-token |
| 4 | `aws eks list-insights --filter categories=UPGRADE_READINESS` | kubernetes-platform-engineer/cheatsheet.md (and added to runbooks/cluster-upgrade.md as the preview step) | **verified**. Shorthand is `categories=...,kubernetesVersions=...,statuses=...`. Categories are UPGRADE_READINESS, MISCONFIGURATION and ROLLBACK_READINESS. | https://docs.aws.amazon.com/cli/latest/reference/eks/list-insights.html |
| 5a | `gcloud beta container backup-restore backups list` | kubernetes-platform-engineer/runbooks/etcd-backup-restore.md B1 | **verified, wording fixed**. The command exists only under `gcloud beta` and `gcloud alpha`; there is no GA path. `--location` and `--backup-plan` are optional (location can also come from the `gkebackup/location` property). The vague "confirm the exact CLI" hedge was replaced with that beta/alpha fact. | https://docs.cloud.google.com/sdk/gcloud/reference/beta/container/backup-restore/backups/list |
| 5b | `az dataprotection backup-instance list -g <rg> --vault-name <vault>` | same | **verified from knowledge** (dataprotection extension; `--resource-group` and `--vault-name` are required). Not fetched this session. | https://learn.microsoft.com/en-us/cli/azure/dataprotection/backup-instance?view=azure-cli-latest |
| 6 | K8s 1.33: Endpoints API deprecated; native sidecars GA | kubernetes-platform-engineer/templates/upgrade-plan.md worked example | **verified, no change**. Both are in v1.33: the stable Endpoints API is deprecated in favour of EndpointSlices, and SidecarContainers graduated to stable. Checked from the release notes as I know them; not fetched this session. | https://kubernetes.io/blog/2025/04/23/kubernetes-v1-33-release/ |
| 7 | `aws health describe-events --filter eventStatusCodes=open,services=<SERVICE>` | site-reliability-engineer/runbooks/dependency-outage.md, cheatsheet.md | **verified**. The docs' own example uses `--filter "services=EC2,eventStatusCodes=closed"`. Status values are open, closed, upcoming. The cheatsheet's support-plan note was corrected to "Business, Enterprise On-Ramp or Enterprise Support". | https://docs.aws.amazon.com/cli/latest/reference/health/describe-events.html |

## 2. Other issues fixed (17)

1. cloud-engineer/cheatsheet.md: the `az vm list-usage --query "[?currentValue>=limit*0.8]"` filter was invalid because JMESPath has no arithmetic. It now filters in jq.
2. cloud-engineer/cheatsheet.md: the NSG Resource Graph KQL now wraps the dynamic `sourceAddressPrefix` in `tostring()` before `in (...)`.
3. devops-engineer/cheatsheet.md: `gitleaks detect --source .` is deprecated, replaced with `gitleaks git --log-opts="--all" .` (8.19+), with the old form noted.
4. devops-engineer/runbooks/terraform-state-lock-and-drift.md: S3 `use_lockfile` version corrected to "1.10+, GA in 1.11".
5. devops-engineer/runbooks/rollback-bad-release.md: `kubectl argo rollouts undo` marked ⚠️.
6. Same file: ECS `update-service` rollback marked ⚠️, with a `describe-task-definition` preview added first.
7. Same file: App Service slot swap now shows `--action preview` first and marks the swap ⚠️ (`--action reset` cancels a preview).
8. kubernetes-platform-engineer/runbooks/cluster-upgrade.md: EKS, AKS and GKE control-plane upgrades marked ⚠️ one-way, with preview steps added (`aws eks list-insights`, `az aks get-upgrades`).
9. Same file: `kubectl get events --field-selector reason=FailedEviction` replaced. Drains blocked by a PDB get a 429 from the API and generate no such event. The new jq query lists PDBs with `disruptionsAllowed==0`.
10. kubernetes-platform-engineer/runbooks/etcd-backup-restore.md: `etcdutl snapshot status` added as an integrity check before `snapshot restore`.
11. kubernetes-platform-engineer/runbooks/node-notready.md: `kubectl delete node` marked ⚠️.
12. kubernetes-platform-engineer/cheatsheet.md: the Helm 4 rename of `--atomic` to `--rollback-on-failure` is noted.
13. site-reliability-engineer/runbooks/latency-spike.md: `kubectl delete pod` marked ⚠️.
14. site-reliability-engineer/cheatsheet.md: AWS Health API support-plan note corrected (same change as queue item 7).
15. "Suggested defaults, tune to your environment" label added above 18 threshold or target tables. Files: cloud README (3 tables), account-vending-request, tagging-and-cost-policy, devops README (4), cicd-pipeline-security-standard, iac-module-standard, secrets-management-standard, SRE README (2), slo-sli-definition (budget policy), k8s README (2), upgrade-plan (rings).
16. Inline suggested-default labels added in dr-failover-test (test cadence), disk-full (trigger thresholds) and rotate-ci-secret (7-day delete).
17. Error budget table arithmetic in the SRE cheatsheet checked: all 15 cells, the 14.4 burn rate maths and the multi-window pairs are correct. No change.

Checked with no issues found:
- Style: no em or en dashes, none of the banned words, no emails (so no placeholder emails needed changing), no personal names or employers.
- Links: there are no markdown links in these folders. All backtick file references (`templates/...`, `runbooks/...`, `../../devops-engineer/runbooks/rollback-bad-release.md`) resolve.

Fully reviewed:
- All 4 cheatsheets.
- cloud runbooks: certificate-expiry, dr-failover-test, quota-limit-hit. Commands only in vm-instance-unreachable.
- devops runbooks: terraform-state-lock-and-drift, rollback-bad-release, rotate-ci-secret. Commands only in broken-pipeline-after-action-update.
- SRE runbooks: disk-full, dependency-outage, high-error-rate. Destructive commands only in latency-spike.
- k8s runbooks: etcd-backup-restore, cluster-upgrade, compromised-pod, node-notready. Commands only in admission-policy-blocking-deploys.
- Templates and READMEs: inline commands only.

## 3. Uncertain or for a second look

- Item 1: whether `az keyvault certificate create` actually rejects the read-only `id` and `attributes` fields is not documented. The fix avoids the question rather than settling it.
- Items 5b and 6: verified from knowledge, not fetched this session.
- Helm 4 `--atomic` rename: from memory of the Helm 4 release notes, not fetched.
- Terraform `use_lockfile` (experimental in 1.10, GA in 1.11): from memory, not fetched.
- cloud-engineer/cheatsheet.md: CIS AWS control numbers (1.4, 1.5, 5.2, 5.6) match CIS AWS Foundations v3.0. Newer benchmark versions may renumber them; whoever owns control mapping should confirm the target benchmark version.
- quota-limit-hit.md mentions `gcloud beta quotas preferences create`. It is already hedged in the text and may be GA now. Not checked.
- aws acm list-certificates (cloud cheatsheet and certificate-expiry): by default it may not return every key type unless `--includes keyTypes=...` is set. Left unchanged, but worth a note if the reviewer agrees.

