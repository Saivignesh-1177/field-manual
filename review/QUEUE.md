# Items writers flagged as unverified (check in review stage)

## detection / soc / ir / vuln
- SentinelHealth Status values; _LogOperation Category "Ingestion"
- sigma-cli backends/pipelines: kusto+microsoft_xdr, splunk+splunk_windows
- az rest SecurityInsights api-version 2023-02-01 (check newer GA)
- Athena CloudTrail table column names (console-created)
- AADUserRiskEvents, EmailAttachmentInfo, DeviceRegistryEvents usage
- OfficeActivity ops FileSyncDownloadedFull, AddedToSecureLink; DeviceFileEvents FileOriginUrl, InitiatingProcessAccountUpn; userReportedSuspiciousActivity
- Get-MessageTraceV2; AKSAudit resource-specific columns
- gh repo edit --accept-visibility-change-consequences; secret-scanning alert PATCH
- AWSCompromisedKeyQuarantine policy version
- KEV CSV column order; Resource Graph CVE lookup
- inspector2 exploitAvailable filter, list-coverage-statistics --group-by SCAN_STATUS_REASON, batch-get-account-status
- DeviceInfo.IsInternetFacing

## grc / isa / iam / shared
- zones.md legend O/C/K vs handbooks O/C/I: unify; reconcile zones.md role list with final roles/ slugs (it names network-security-engineer, appsec-engineer, devsecops-engineer, security-architect which don't exist; map to security-engineer, devops-engineer etc.)
- zones.md ownership: Data->security-architect, Workload->cloud-security-engineer (judgement; security-architect folder doesn't exist)
- HIPAA Security Rule final-rule status late 2026; 164.314(a)
- crosswalk partial mappings (PL-2, ISO 8.9/8.16, SOC2 CC4.1/CC5.1/CC6.1/CC7.1); PCI 12.4.1/12.4.2, 10.7.2 vs 10.7.1
- PCI IDs: 7.2.2-7.2.4, 8.2.5, 8.2.6, 8.6.1-8.6.3, 12.5.1, 12.6.1-12.6.3.1, 12.10.2
- CIS v8 1.1, 2.1, 5.3-5.6, 6.3-6.5; AI RMF GOVERN 2; CSF 2.0 GV.OV; SP 800-63-4 links
- IAM: passKeyDeviceBound value; /beta/reports/servicePrincipalSignInActivities; Update-MgUser -OnPremisesExtensionAttributes; Okta OIDC app body; template IDs 8adf8e6e-67b2-4cf2-a259-e3dc5476c621 (non-gallery app) and 62e90394-69f5-4237-9190-012177145e10 (Global Admin); GNU date -d portability
- ISA: Lock-MgDeviceManagementManagedDeviceRemote, Clear-MgDeviceManagementManagedDevice, New-ComplianceSearchAction -Purge -PurgeType SoftDelete, New-TenantAllowBlockListItems, employeeLeaveDateTime
- GRC: aws artifact list-reports; AuditLogs Role.DisplayName KQL; gh api orgs/<org>/members?filter=2fa_disabled
- Label own defaults (sample sizes, exception terms, thresholds) as "suggested defaults"
- Placeholder email domain: standardize on user@contoso.example style (reserved .example)

## cloud-sec / ai-sec / appsec
- garak --model_type/--model_name vs --target_type/--target_name (current release)
- gitleaks v8.19+ subcommands git/dir, --pre-commit --staged
- osv-scanner v2 `scan source -r .`; modelscan -p; picklescan --path/--huggingface
- checkov CKV_AWS_20, CKV_AZURE_59 meanings
- securityhub update-organization-configuration CENTRAL syntax
- Defender pricing plan names (AI, CloudPosture)
- SecurityAlert AlertType startswith "AI."; AWSCloudTrail UserIdentityAccountId == "anonymous"
- Bedrock invocation log fields identity.arn, input.inputTokenCount, output.outputTokenCount
- ISO 42001 Annex A sub-controls; ATLAS AML.T0053/T0056/T0070

## cloud-eng / devops / sre / k8s
- az keyvault certificate create -p "$(... show --query policy)" may include rejected fields
- az pipelines runs list --result failed
- gh api orgs/<org>/audit-log?phrase=hashed_token:<hash>
- aws eks list-insights --filter categories=UPGRADE_READINESS shorthand
- gcloud beta container backup-restore backups list; AKS Backup CLI
- K8s 1.33: Endpoints API deprecated; native sidecars GA
- aws health describe-events --filter eventStatusCodes=open,services=<SERVICE>
