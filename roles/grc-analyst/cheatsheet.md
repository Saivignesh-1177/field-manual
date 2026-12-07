# GRC Analyst: Cheatsheet

Purpose: the evidence pulls, rules of thumb and decisions a GRC analyst uses every week, on one page.
Use when: collecting evidence, scoring a risk, picking a sample size, or deciding between exception, acceptance and finding.

All commands are read-only unless marked. Run them with a read-only audit role. Save output with the date in the filename and hash it (see "Evidence integrity").

## Evidence integrity (do this for every pull)

| Command | Why |
|---|---|
| `mkdir -p evidence/$(date +%F)/<control-id>` | One folder per control per pull date, so the period is obvious. |
| `sha256sum evidence/2026-12-07/*/* > evidence/2026-12-07/SHA256SUMS` | Proves the file was not edited after collection. |
| `Get-FileHash -Algorithm SHA256 .\evidence\2026-12-07\*\* \| Export-Csv .\evidence\2026-12-07\SHA256SUMS.csv -NoTypeInformation` | Same on Windows. |
| `aws sts get-caller-identity > evidence/2026-12-07/<control-id>/whoami.json` | Records which identity pulled the evidence. |
| `az account show --output json > evidence/2026-12-07/<control-id>/whoami.json` | Same for Azure. |

Evidence item minimum fields: system, account or subscription, exact command or report path, UTC timestamp, puller, hash.

## Identity evidence (Identity zone)

| Command | Why |
|---|---|
| `aws iam generate-credential-report` | Starts the report (rerun until State is COMPLETE). |
| `aws iam get-credential-report --query Content --output text \| base64 -d > cred-report.csv` | All IAM users with MFA status, key age, last use. Tests NIST AC-2, IA-2, PCI 8.2.6. |
| `aws iam list-users --query 'Users[].[UserName,CreateDate,PasswordLastUsed]' --output table` | Quick view of IAM users that should mostly not exist in an SSO setup. |
| `aws iam get-account-password-policy` | Password policy evidence (errors if none is set: that is itself a finding). |
| `aws iam list-entities-for-policy --policy-arn arn:aws:iam::aws:policy/AdministratorAccess` | Who holds full admin. Tests least privilege, NIST AC-6. |
| `Connect-MgGraph -Scopes "AuditLog.Read.All","Directory.Read.All","Policy.Read.All"` | Read scopes for the Entra pulls below. |
| `Get-MgReportAuthenticationMethodUserRegistrationDetail -All \| Where-Object { -not $_.IsMfaRegistered } \| Select-Object UserPrincipalName,UserType` | Users with no MFA method registered. |
| `Get-MgUser -All -Property UserPrincipalName,AccountEnabled,SignInActivity \| Select-Object UserPrincipalName,AccountEnabled,@{n='LastSignIn';e={$_.SignInActivity.LastSignInDateTime}}` | Last sign-in for dormant account testing. |
| `Get-MgDirectoryRole \| ForEach-Object { $r=$_; Get-MgDirectoryRoleMember -DirectoryRoleId $r.Id \| Select-Object @{n='Role';e={$r.DisplayName}},Id }` | Active directory role holders (pair with PIM eligible assignments). |
| `Get-MgIdentityConditionalAccessPolicy \| Select-Object DisplayName,State,ModifiedDateTime` | Conditional Access policies and state, evidence for MFA enforcement design. |
| `az role assignment list --all --include-inherited --output table` | Azure RBAC for the current subscription. |
| `gh api "orgs/<org>/members?filter=2fa_disabled" --paginate --jq '.[].login'` | GitHub org members without 2FA (the `2fa_disabled` filter works only for an org owner token). |

## Infrastructure and configuration evidence (Workload, Network, Data)

| Command | Why |
|---|---|
| `aws configservice describe-compliance-by-config-rule --compliance-types NON_COMPLIANT` | Config rules failing now. Continuous evidence for CM-6, PCI 2.2. |
| `aws securityhub get-findings --filters '{"ComplianceStatus":[{"Value":"FAILED","Comparison":"EQUALS"}],"RecordState":[{"Value":"ACTIVE","Comparison":"EQUALS"}]}' --max-items 200` | Failed standard checks with resource detail. |
| `aws cloudtrail describe-trails` and `aws cloudtrail get-trail-status --name <trail-name>` | Logging enabled and delivering. NIST AU-2, PCI 10.2. |
| `aws s3api get-bucket-encryption --bucket <bucket>` | Encryption at rest per bucket. NIST SC-28. |
| `aws kms get-key-rotation-status --key-id <key-id>` | Key rotation evidence. PCI 3.7. |
| `aws backup list-backup-jobs --by-state COMPLETED --by-created-after 2026-11-01` | Backup ran during the period. CP-9, A1.2. |
| `aws organizations list-accounts --query 'Accounts[].[Id,Name,Status]' --output table` | Account population for scoping and completeness checks. |
| `az policy state summarize --subscription <subscription-id>` | Azure Policy compliance totals. |
| `az policy state list --subscription <subscription-id> --filter "complianceState eq 'NonCompliant'" --query "[].{policy:policyDefinitionName,resource:resourceId}" --output table` | Which resources fail which policy. |
| `az security secure-scores list --output table` | Defender for Cloud secure score trend point. |
| `az graph query -q "Resources \| summarize count() by type \| order by count_ desc"` | Asset population for inventory completeness (resource-graph extension). |
| `kubectl get clusterrolebindings -o wide` | Cluster-wide RBAC for privileged access review. |

## Delivery evidence (change management)

| Command | Why |
|---|---|
| `gh api repos/<org>/<repo>/branches/main/protection` | Branch protection settings for the default branch. CM-3, SOC 2 CC8.1. |
| `gh api repos/<org>/<repo>/rulesets` | Repository rulesets (newer replacement for branch protection). |
| `gh pr list --repo <org>/<repo> --state merged --search "merged:2026-07-01..2026-09-30" --limit 500 --json number,title,mergedAt,author,reviewDecision` | Population of merged changes for sampling. |
| `gh pr view <number> --repo <org>/<repo> --json reviews,mergedBy,commits,statusCheckRollup` | Per-sample evidence: approver differs from author, checks passed. |

## Log queries (KQL, Sentinel / Defender)

```kql
// Directory role assignments during the audit period (privileged change evidence)
AuditLogs
| where TimeGenerated between (datetime(2026-07-01) .. datetime(2026-09-30))
| where OperationName has "Add member to role"
| extend Props = TargetResources[0].modifiedProperties
| mv-apply p = Props on (where tostring(p.displayName) == "Role.DisplayName" | project Role = trim(@'"', tostring(p.newValue)))
| project TimeGenerated, InitiatedBy=tostring(InitiatedBy.user.userPrincipalName), Target=tostring(TargetResources[0].userPrincipalName), Role
```

```kql
// Sign-ins without MFA to cloud admin portals, last 30 days
SigninLogs
| where TimeGenerated > ago(30d)
| where AppDisplayName in ("Azure Portal","Microsoft Azure Management")
| where ResultType == "0" and AuthenticationRequirement == "singleFactorAuthentication"
| summarize count() by UserPrincipalName
```

## Risk scoring (house method, see templates/risk-register.md)

Bands, deadlines and acceptance limits below are suggested defaults, tune to your environment and risk appetite.

| Score = Likelihood (1-5) x Impact (1-5) | Band | Action |
|---|---|---|
| 20-25 | Critical | Treat now. Exec owner. Acceptance only by executive committee, max 6 months. |
| 12-19 | High | Treatment plan within 30 days. Acceptance by CISO plus business exec, max 12 months. |
| 6-11 | Medium | Treat within budget cycle. Acceptance by CISO, max 12 months. |
| 1-5 | Low | Accept or monitor. Risk owner can accept. |

## Sample sizes (common audit practice for operating effectiveness)

Suggested defaults, tune to your environment and your auditor's methodology.

| Control frequency | Population (approx per year) | Sample |
|---|---|---|
| Annual | 1 | 1 |
| Quarterly | 4 | 2 |
| Monthly | 12 | 2-3 |
| Weekly | 52 | 5-10 |
| Daily | 250-365 | 20-40 |
| Many times a day / per event | over 365 | 25-60 |
| Automated control | n/a | 1 instance plus evidence the configuration did not change in the period (test of one) |

Your auditor's methodology decides; agree sample sizes at kickoff. Any exception in a sample: expand sample or report a deviation, never swap the sample.

## Which instrument do I use?

| Situation | Use |
|---|---|
| A known gap we will fix by a date | POA&M item ([templates/poam.md](templates/poam.md)) |
| A policy requirement that cannot be met for a specific system, for a fixed time, with a compensating control | Security exception ([../../shared/security-exception.md](../../shared/security-exception.md)) |
| A risk leadership chooses to carry without further treatment | Risk acceptance ([templates/risk-acceptance.md](templates/risk-acceptance.md)) |
| Auditor-identified control failure | Audit finding, logged into POA&M |
| A design choice with security trade-offs | Decision record ([../../shared/decision-record.md](../../shared/decision-record.md)) |
| New vendor that touches data | Vendor review ([templates/vendor-security-review.md](templates/vendor-security-review.md)) |

## Design vs operating effectiveness

| Test | Question | Evidence |
|---|---|---|
| Design (Type I, ISO stage 1) | If it ran as written, would it address the risk? | Policy, procedure, configuration, walkthrough of one instance |
| Operating (Type II, ISO stage 2, PCI) | Did it run every time, all period? | Population plus sample, system logs, tickets with timestamps |

## Fast checks before you send anything to an auditor

- [ ] Evidence shows the system name and the date or period.
- [ ] Population is complete (state the source and the count, reconcile to another source when possible).
- [ ] Approver is not the requester (segregation of duties).
- [ ] Timestamps fall inside the audit period.
- [ ] No secrets, customer data or PHI/PAN in the file. Redact and note the redaction.
- [ ] File is hashed and listed in the evidence index.
