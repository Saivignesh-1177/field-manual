# Technical review notes: detection-engineer, soc-analyst, incident-responder, vulnerability-management-engineer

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
