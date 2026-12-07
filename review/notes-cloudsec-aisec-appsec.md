# Review notes: cloud-security-engineer, ai-security-engineer, security-engineer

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
