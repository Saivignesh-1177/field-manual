# Cloud Security Engineer (Azure, AWS, Microsoft 365)

Handbook for the engineer who owns guardrails, posture and secure architecture across Azure, AWS and the Microsoft 365 tenant.
Use when: you are starting in the role, hiring for it, planning its quarter, or deciding who owns a cloud security problem.

## What the role owns

You own the preventive and detective controls that sit between the cloud platform team and the workloads. In practice that means:

- The landing-zone guardrails: Azure Policy and management group hierarchy, AWS Organizations SCPs, RCPs and declarative policies, tenant-wide Entra settings.
- Cloud security posture: Defender for Cloud and AWS Security Hub CSPM (plus GuardDuty, Inspector, Access Analyzer) are turned on, tuned, and their findings reach an owner.
- Secure reference architectures and the architecture review gate for new cloud services.
- Key management design (Key Vault, KMS, Managed HSM) and secrets handling patterns.
- Cloud-native incident containment: you are the hands on the console when the SOC escalates a cloud incident.

You do not own: day-to-day user lifecycle (IAM engineer), alert triage queue (SOC), patching of guest OS (platform or workload team), the risk register itself (GRC). You feed all of them.

## Zone-by-zone responsibilities

### Identity
| Responsibility | Azure / M365 | AWS | Control refs |
|---|---|---|---|
| No standing high privilege | PIM for Entra roles and Azure RBAC Owner/Contributor/User Access Administrator; eligible not active | IAM Identity Center permission sets; no IAM users with console access; break-glass only | NIST 800-53 AC-2, AC-6(5), AC-6(7); MCSB PA-1, PA-2 |
| Workload identity over secrets | Managed identities, workload identity federation for GitHub/AKS | IAM roles, IRSA / EKS Pod Identity, OIDC for CI | IA-5, IA-9; MCSB IM-3 |
| Conditional access baseline | Phishing-resistant MFA for admins, block legacy auth, device compliance for admin portals | SCP to require MFA on sensitive actions is weak; enforce at IdP | IA-2(1), IA-2(2), AC-7 |
| Root / Global Admin | 2 break-glass accounts, FIDO2, excluded from CA with sign-in alerting | Root MFA (hardware), no root keys, centralized root access management | AC-2(1); CIS AWS section 1 |
| Unused permissions | Entra access reviews, Defender CIEM recommendations | Access Analyzer unused access, service last accessed | AC-6(7), AC-2(3) |

### Network
| Responsibility | Azure | AWS | Control refs |
|---|---|---|---|
| No management ports from internet | Policy deny on NSG rules 22/3389 from `*`; Bastion or JIT | SCP or Config rule; SSM Session Manager | SC-7, AC-17; MCSB NS-1 |
| PaaS private by default | Private endpoints, `publicNetworkAccess=Disabled` policy | VPC endpoints, endpoint policies, `aws:SourceVpce` conditions | SC-7(4); MCSB NS-2 |
| Egress control | Azure Firewall / NVA with FQDN rules, forced tunnelling | Network Firewall or proxy, Route 53 Resolver DNS Firewall | SC-7(5) |
| Flow and DNS logging | VNet flow logs, DNS logs to Log Analytics | VPC Flow Logs, Resolver query logs | AU-12, SI-4 |

### Data
| Responsibility | Azure | AWS | Control refs |
|---|---|---|---|
| Block public storage | `allowBlobPublicAccess=false` by policy | S3 Block Public Access at org/account level | AC-3, SC-7; AWS FSBP S3.1, S3.8 |
| Encryption and keys | CMK where data class requires; Key Vault purge protection, RBAC mode | KMS CMK with rotation, key policy least privilege | SC-12, SC-13, SC-28; MCSB DP-5, DP-6; FSBP KMS.4 |
| Data perimeter | Policy on allowed locations, storage firewall | RCPs and VPC endpoint policies for identity/resource/network perimeter | AC-4, SC-7 |
| M365 data | Sensitivity labels, DLP, external sharing defaults | n/a | AC-4, AC-21 |

### Workload (compute, containers, serverless)
| Responsibility | What you do | Control refs |
|---|---|---|
| Plans on | Defender for Servers / Containers / Storage / Key Vault / App Service; Inspector, GuardDuty runtime and EKS protection | SI-4, RA-5 |
| Hardened images | Golden image pipeline with CIS-hardened base, IMDSv2 required (AWS), no public IPs by default | CM-2, CM-6 |
| Kubernetes | AKS/EKS private API server, Entra/IAM auth, Pod Security admission `restricted` for app namespaces | AC-6, CM-7 |
| Serverless | Function app managed identity, no secrets in app settings, Lambda execution roles scoped per function | AC-6, IA-5 |

### Detection & Response
| Responsibility | What you do | Control refs |
|---|---|---|
| Log sources | Activity log, Entra sign-in and audit, CloudTrail org trail, Config, GuardDuty into SIEM | AU-2, AU-6, AU-12 |
| Cloud detections | Co-author analytics with SOC: key creation, policy changes, public exposure, logging disabled (ATT&CK T1562.008) | SI-4, IR-4 |
| Containment hands | Runbooks in this folder; pre-approved break-glass for containment | IR-4, IR-5 |
| Log integrity | Immutable storage or Object Lock for audit logs, SCP deny on `cloudtrail:StopLogging` | AU-9 |

### Governance (risk, compliance, evidence)
| Responsibility | What you do | Control refs |
|---|---|---|
| Benchmark mapping | Maintain mapping of guardrails to MCSB, CIS Azure, CIS AWS, AWS FSBP | CA-2, CA-7 |
| Exceptions | Run the exception process with expiry and compensating controls ([template](templates/exception-request.md)) | RA-7, CA-5 |
| Evidence | Export compliance state monthly; keep policy definitions in git as evidence of design | CA-7, CA-5 |
| Inventory | Resource Graph and AWS Config aggregator as the source of truth for what exists | CM-8 |

### Delivery (CI/CD, IaC, supply chain)
| Responsibility | What you do | Control refs |
|---|---|---|
| IaC scanning | checkov / trivy config in PR checks; policy-as-code for Azure Policy and SCPs | SA-11, CM-3 |
| Pipeline identity | OIDC federation from GitHub/Azure DevOps; no long-lived cloud keys in CI | IA-5, SR-3 |
| Guardrails as code | Policy and SCP changes go through PR review, plan output attached | CM-3, CM-5 |

### AI Systems
| Responsibility | What you do | Control refs |
|---|---|---|
| AI service perimeter | Azure OpenAI / AI Foundry and Bedrock: private endpoints, local auth disabled, managed identity only | SC-7, IA-2 |
| Model access governance | Policy for allowed models and regions; Bedrock model access granted per account | CM-7 |
| Hand-off | Threat model and prompt-layer controls owned by [AI security engineer](../ai-security-engineer/README.md) | n/a |

## Cadence

| When | Task |
|---|---|
| Daily | Review new critical/high CSPM findings and GuardDuty / Defender alerts escalated by SOC. Check that no guardrail deployment failed overnight. |
| Weekly | Triage CSPM findings older than SLA with owners ([triage template](templates/cspm-finding-triage-record.md)). Review new Owner / AdministratorAccess grants. Review new public endpoints from Resource Graph / Config. |
| Monthly | Secure score and FSBP score trend. Exception register review: anything expiring in 30 days. Access Analyzer unused access sweep. Key rotation report. |
| Quarterly | Full [baseline review](templates/cloud-security-baseline-review.md) per landing zone. Break-glass test. Tabletop one cloud runbook with SOC. Review new cloud services announced and decide allow/deny. |
| Annual | Re-baseline against the latest CIS / MCSB / FSBP versions. Penetration test of landing zone with external party. Rewrite the reference architectures that drifted. |

## First 30 / 60 / 90 days

| Window | Goals | Evidence you delivered |
|---|---|---|
| 0-30 | Get read access everywhere (Security Reader / Reader at root MG, SecurityAudit in every AWS account via delegated admin). Build the inventory: subscriptions, accounts, tenants, who owns each. Confirm logging: org CloudTrail, activity log export, Entra logs to SIEM. Run one baseline review on the most critical landing zone. | Inventory sheet, logging gap list, first baseline review |
| 31-60 | Close top 5 exposure findings (public storage, keys older than 90 days, internet-exposed management ports, standing Global Admin, root keys). Turn on missing Defender plans / Security Hub standards in delegated admin model. Publish exception process. | Before/after counts, exception register live |
| 61-90 | Ship guardrails as code in a repo with PR review. Agree SLAs with platform and workload teams. Run first tabletop of the [leaked access key runbook](runbooks/leaked-access-key.md). Present posture metrics to leadership. | Guardrail repo, SLA doc, tabletop notes, metrics deck |

## Metrics

Targets and SLAs below are a suggested default, tune to your environment.

| Metric | Formula | Target range | Notes |
|---|---|---|---|
| Critical exposure count | Count of open findings in {public storage, admin port open to internet, root/GA without MFA, active key > 90 d} | 0; alert at 1 | Track per landing zone |
| CSPM finding SLA adherence | Findings closed within SLA / findings closed in period | 90-100% | SLA suggestion: critical 7 d, high 30 d, medium 90 d |
| Mean time to remediate critical | Sum(close time - first seen) / count, critical only | < 7 days | Use first-seen, not ticket created |
| Guardrail coverage | Subscriptions or accounts with baseline policy set assigned / total | 100% | New accounts must inherit at creation |
| Standing privilege ratio | Active (non-PIM, non-JIT) privileged assignments / all privileged assignments | < 10% | Break-glass excluded |
| Long-lived credential count | IAM user access keys + app registration secrets + storage account keys in use | Trending down, quarter on quarter -25% | Workload identity is the replacement |
| Secure score / FSBP score | Vendor score per environment | Azure > 75%, FSBP > 85% | Use as trend, not target to game |
| Exception health | Exceptions past expiry / total open exceptions | 0% | Expired exception = open finding |
| Detection coverage for cloud control-plane | Implemented cloud ATT&CK techniques with tested detections / prioritized list | > 70% | Prioritized list agreed with SOC |

## RACI with neighbouring roles

R = responsible, A = accountable, C = consulted, I = informed.

| Activity | Cloud security eng | [Cloud engineer](../cloud-engineer/README.md) | [IAM engineer](../iam-engineer/README.md) | [SOC analyst](../soc-analyst/README.md) | [GRC analyst](../grc-analyst/README.md) | Workload owner |
|---|---|---|---|---|---|---|
| Landing-zone guardrail design | A/R | C | C | I | C | I |
| Guardrail deployment pipeline | C | A/R | I | I | I | I |
| CSPM tooling and tuning | A/R | C | I | C | I | I |
| Remediating a workload finding | C | C | I | I | I | A/R |
| Conditional access policies | C | I | A/R | I | I | I |
| Cloud incident triage | C | I | I | A/R | I | I |
| Cloud incident containment | R | C | C | A | I | C |
| Exception approval | R (recommend) | I | I | I | C | A (risk owner) |
| Control-to-framework mapping | R | I | I | I | A | I |
| Key management design | A/R | C | I | I | C | C |

## Failure modes

Durations in fixes are a suggested default, tune to your environment.

| Failure | Symptom | Fix |
|---|---|---|
| Dashboard without owners | Thousands of findings, nobody assigned | Route findings by tag (`owner`, `cost-center`) and refuse untagged resources by policy |
| Audit-only forever | All policies in `Audit`/detective mode for a year | Promote to `Deny` per policy with a dated plan; exceptions for the rest |
| Guardrails that break deploys | Teams bypass via exceptions or shadow accounts | Test new SCP/policy in a sandbox OU/MG first, publish a change notice 2 weeks ahead |
| Score chasing | Secure score up, real exposure unchanged | Report the critical exposure metric first, score second |
| Hero containment | One person can do containment, nobody else has rights | Pre-approved break-glass role, runbooks rehearsed by at least 3 people |
| Single cloud blind spot | Azure tight, AWS shadow accounts untracked | Org-level enrollment check: every account in Organizations, every subscription under a managed MG |
| Exceptions with no end | Exception register only grows | Max 180 days, auto-expire, renewals need new evidence |

## What good looks like

| Level | Signals |
|---|---|
| Junior | Runs the cheatsheet queries without help. Triages a CSPM finding to a clear owner with evidence. Follows a runbook end to end and keeps the evidence. Asks before changing a guardrail. |
| Mid | Designs a guardrail with a rollout plan and rollback. Writes Azure Policy / SCP as code with tests. Leads containment for a leaked key. Reduces a finding class to zero, not just individual findings. |
| Senior | Sets the landing-zone security architecture across both clouds and M365. Chooses what not to enforce and documents why. Negotiates SLAs with platform and product leadership. Turns incidents into new preventive controls. Mentors others into containment rotation. |

## Interview signals

- Can explain the difference between an SCP, a permissions boundary, an RCP and a resource policy, and when each is the right tool.
- Knows why `Microsoft.Authorization/roleAssignments/write` at subscription scope is equal to Owner in practice.
- Talks about rollout and blast radius before talking about the control.
- Has a real story about a finding class driven to zero.

## Files in this folder

- [cheatsheet.md](cheatsheet.md)
- Templates: [baseline review](templates/cloud-security-baseline-review.md) · [guardrail design record](templates/landing-zone-guardrail-design-record.md) · [CSPM triage](templates/cspm-finding-triage-record.md) · [architecture review](templates/security-architecture-review.md) · [exception request](templates/exception-request.md)
- Runbooks: [public storage exposure](runbooks/public-storage-exposure.md) · [leaked access key](runbooks/leaked-access-key.md) · [overprivileged role cleanup](runbooks/overprivileged-role-cleanup.md) · [Defender for Cloud / Security Hub onboarding](runbooks/cspm-onboarding.md) · [key rotation](runbooks/key-rotation.md)

## References
- NIST SP 800-53 Rev 5: https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final
- Microsoft cloud security benchmark: https://learn.microsoft.com/security/benchmark/azure/
- CIS Benchmarks (Azure, AWS, M365): https://www.cisecurity.org/cis-benchmarks
- AWS Foundational Security Best Practices: https://docs.aws.amazon.com/securityhub/latest/userguide/fsbp-standard.html
- MITRE ATT&CK Cloud matrix: https://attack.mitre.org/matrices/enterprise/cloud/
