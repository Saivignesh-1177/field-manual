# Runbook: onboarding Defender for Cloud and AWS Security Hub CSPM

Turn on cloud posture management across all Azure subscriptions and AWS accounts with central administration, so new scopes are covered automatically.
Use when: standing up posture management, adding a new tenant / organization, or fixing coverage gaps found in a baseline review.

Controls: NIST CA-7, RA-5, SI-4, CM-8; MCSB LT-1, PV-5; AWS FSBP (whole standard). Naming note: in late 2025 AWS renamed the existing service to "Security Hub CSPM" and launched a broader "Security Hub"; the CLI namespace for CSPM remains `securityhub`. Check current console naming before writing internal docs.

## Trigger
- New organization / tenant, or baseline check W1 / G3 fails
- Coverage metric under 100%

## Preconditions
- Azure: Owner or Security Admin at root management group (via PIM); all subscriptions under a managed MG
- AWS: access to the Organizations management account once (for delegation), then a dedicated security tooling account as delegated admin
- Cost estimate signed off: Defender plans and Security Hub checks bill per resource; get a number before turning everything on
- AWS Config recording enabled in every account and region you want Security Hub CSPM to evaluate (its controls depend on Config)

## Part A: Azure (Defender for Cloud)

### A1. Check current state per subscription
```bash
for s in $(az account list --query "[].id" -o tsv); do
  echo "== $s"; az security pricing list --subscription "$s" --query "value[].{plan:name,tier:pricingTier}" -o table
done
```

### A2. Decide plans
| Plan (`az security pricing` name) | Turn on when |
|---|---|
| `CloudPosture` (Defender CSPM) | Always, for attack path analysis and agentless scanning |
| `VirtualMachines` (Servers P1/P2) | Any VMs / Arc servers; P2 if you need file integrity monitoring and agentless vuln scan |
| `Containers` | AKS or container registries |
| `StorageAccounts` | Storage holding internal or higher data |
| `KeyVaults` | Always for production |
| `Arm` (Resource Manager) | Always |
| `SqlServers`, `SqlServerVirtualMachines`, `OpenSourceRelationalDatabases`, `CosmosDbs` | Matching data services in use |
| `AI` (AI services threat protection) | Azure OpenAI / AI Foundry in use |

### A3. Enable at scale with policy, not per subscription
Assign Microsoft's built-in "Configure Microsoft Defender for ... plan" DeployIfNotExists policies (or the initiative your org uses) at the root MG so new subscriptions are covered at creation. Remediate existing subscriptions with a remediation task.
```bash
az policy definition list --query "[?contains(displayName,'Configure Microsoft Defender') && policyType=='BuiltIn'].{name:name,display:displayName}" -o table
az policy assignment create --name defender-<plan> --policy <definition-name> --scope /providers/Microsoft.Management/managementGroups/<root-mg-id> --mi-system-assigned --location <region>
az policy remediation create --name rem-defender-<plan> --policy-assignment defender-<plan> --management-group <root-mg-id>
```
Grant the assignment's managed identity the roles named in the policy definition (`roleDefinitionIds`) at the same scope, or remediation fails silently.

Single subscription, for testing:
```bash
az security pricing create --name CloudPosture --tier Standard --subscription <subscription-id>
```

### A4. Export and route
- Continuous export of alerts and recommendations to the central Log Analytics workspace (Defender for Cloud > Environment settings > Continuous export, or policy "Deploy export to Log Analytics workspace for Microsoft Defender for Cloud alerts and recommendations")
- Connect Defender for Cloud to Defender XDR / Sentinel through the data connector so alerts land in the SOC queue
- Add the security contact email (distribution list, not a person) per subscription

### A5. Connect AWS to Defender for Cloud (optional)
If you want one pane for both clouds, add the AWS connector in Defender for Cloud and deploy the CloudFormation stack it generates in the management account. Keep Security Hub CSPM as the AWS-native source of truth either way.

## Part B: AWS (Security Hub CSPM, GuardDuty, Inspector, Access Analyzer)

### B1. Delegate administration (from management account)
```bash
aws organizations enable-aws-service-access --service-principal securityhub.amazonaws.com
aws securityhub enable-organization-admin-account --admin-account-id <security-account-id>
aws guardduty enable-organization-admin-account --admin-account-id <security-account-id>
aws inspector2 enable-delegated-admin-account --delegated-admin-account-id <security-account-id>
aws organizations register-delegated-administrator --account-id <security-account-id> --service-principal access-analyzer.amazonaws.com
```
GuardDuty is regional: repeat its delegation in every enabled region. Security Hub CSPM delegation needs repeating per region only with local configuration; central configuration (B2) carries it to linked regions.

### B2. Central configuration (from the delegated admin account, home region)
```bash
aws securityhub create-finding-aggregator --region-linking-mode ALL_REGIONS
aws securityhub update-organization-configuration --no-auto-enable --organization-configuration '{"ConfigurationType":"CENTRAL"}'
```
Then create a configuration policy (enable FSBP and CIS AWS Foundations, disable controls you have documented as not applicable) and associate it with the root:
```bash
aws securityhub list-configuration-policies
aws securityhub start-configuration-policy-association --configuration-policy-identifier <policy-id> --target '{"RootId":"<r-xxxx>"}'
```
Draft the policy JSON in the console first and export it; the structure is long and easy to get wrong by hand.

### B3. Detectors and scanners
```bash
aws guardduty list-detectors
aws guardduty update-organization-configuration --detector-id <detector-id> --auto-enable-organization-members ALL
aws inspector2 enable --resource-types EC2 ECR LAMBDA --account-ids <account-id>
aws accessanalyzer create-analyzer --analyzer-name org-external --type ORGANIZATION
```

### B4. Route findings
- Security Hub CSPM to EventBridge rule on `Security Hub Findings - Imported` with severity filter to the ticketing / SOAR target
- Sentinel AWS connector (S3 + SQS based) for CloudTrail, GuardDuty and VPC flow logs

## Tuning in the first 30 days
1. Pull the top 20 failing controls by resource count.
2. For each, decide: fix at source, suppress as not applicable (record reason), or disable control in configuration policy (needs guardrail design record).
3. Do not bulk-suppress. Each suppression has a reason and review date:
```bash
aws securityhub batch-update-findings --finding-identifiers Id=<finding-id>,ProductArn=<product-arn> --workflow Status=SUPPRESSED --note Text="TRI-<id>: <reason>",UpdatedBy=cloud-security
```
Azure: exempt via policy exemption or the recommendation's exempt action with expiry and reason.

## Verification
```bash
az security pricing list --subscription <new-test-subscription-id> -o table     # plans on without manual action
aws securityhub list-members --only-associated --query "Members[].[AccountId,MemberStatus]" --output table
aws securityhub get-enabled-standards
aws guardduty list-members --detector-id <detector-id> --only-associated true
```
Create a test subscription and a test account in sandbox scopes: both must show plans and standards enabled within 24 hours without manual steps.

## Rollback
- Azure: set the plan back with `az security pricing create --name <plan> --tier Free --subscription <id>`; unassign the policy first or it re-enables.
- AWS: disassociate the configuration policy (`aws securityhub start-configuration-policy-disassociation`) and disable standards per account. Do not disable GuardDuty to save cost without a risk acceptance.

## Evidence to keep
- Plan / standard enablement export per scope, dated
- Policy assignment IDs and configuration policy JSON in git
- Suppression list with reasons
- Cost estimate and actual after first month
