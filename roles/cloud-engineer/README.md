# Cloud Engineer: handbook

Purpose: what a cloud engineer owns across Azure, AWS and GCP (plus the Microsoft 365 admin overlap), how the work is paced and measured, and where the security duties sit.

Use when: you are starting in the role, hiring for it, building a team charter, or settling an argument about who owns a landing zone, a subnet or a backup.

---

## 1. What the role owns

The cloud engineer builds and runs the foundation that everyone else deploys onto: organisation/tenant structure, accounts and subscriptions, networks, shared services (DNS, key management, logging sinks, backup vaults), and the guardrails that keep all of it inside policy. In most organisations the role also inherits Entra ID and Microsoft 365 admin tasks because the tenant is shared.

Security is not a separate job bolted on. A cloud engineer who ships a subnet without flow logs, or a subscription without a policy assignment, has shipped a defect.

| Owns outright | Shares | Does not own (but must not break) |
|---|---|---|
| Org / management group / folder hierarchy | Identity design with IAM team | Application code |
| Account and subscription vending | CI/CD pipelines with DevOps | SIEM detection content |
| Hub-spoke network, IP plan, DNS, private endpoints | Cluster platform with Kubernetes platform team | Data classification decisions |
| Guardrails: SCPs, Azure Policy, GCP Org Policy | SLOs with SRE | Legal/compliance interpretation |
| Backup vaults, DR design and tests | Cost optimisation with FinOps | |
| Central log routing (CloudTrail, Activity Log, Cloud Audit Logs) | Incident response with SOC | |
| Certificate and key lifecycle for platform services | | |

---

## 2. Zone-by-zone responsibilities

Zones follow the manual-wide set. "Floor" is the minimum that must be true on every account/subscription/project; "Senior bar" is what a mature platform looks like.

### Identity

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Admin access to cloud consoles | SSO only, no local IAM users with console passwords, MFA enforced | Just-in-time elevation (Entra PIM, AWS IAM Identity Center with time-bound permission sets, GCP PAM) with approval and session logging | NIST 800-53 AC-2, AC-6, IA-2(1) |
| Break-glass accounts | 2 per tenant/org, hardware-key MFA, excluded from CA only where required, sign-in alerts | Quarterly login test with evidence, credentials in sealed split custody | AC-2, AC-6(5) |
| Workload identity | Managed identities / IAM roles / service accounts, no long-lived keys in code | Workload identity federation for CI and cross-cloud, key creation blocked by policy (GCP `iam.disableServiceAccountKeyCreation`) | IA-5, SC-12 |
| Root / Global Admin | Root has MFA and no access keys (CIS AWS 1.4, 1.5); Global Admin count 2 to 4 | Root actions alerted; Global Admin only via PIM | AC-6(9) |
| M365 overlap | Conditional Access baseline, legacy auth blocked, admin roles reviewed | Authentication strengths, phishing-resistant MFA for admins | IA-2(6), AC-17 |

### Network

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| IP plan | Non-overlapping CIDRs recorded in one source of truth (IPAM or the network design record) | Allocated by automation (AWS VPC IPAM, Azure Virtual Network Manager IPAM), never by hand | CM-8, SC-7 |
| Topology | Hub-spoke or Transit Gateway / Virtual WAN; spokes do not peer each other directly | Central egress with inspection, forced tunnelling, east-west segmentation | SC-7, SC-7(5) |
| Inbound exposure | No 0.0.0.0/0 on 22/3389 (CIS AWS 5.2, CIS Azure 6.1/6.2); public endpoints go through WAF/ALB/Front Door | Public IP creation denied by policy outside an approved list | SC-7, AC-4 |
| PaaS access | Private endpoints / PrivateLink / Private Service Connect for data services | Public network access disabled by policy on storage, key vaults, databases | SC-7(4) |
| Flow logs | VPC flow logs / VNet flow logs / VPC flow logs (GCP) on every network, routed centrally | Retained 90+ days hot, queried by SOC | AU-2, AU-12, SI-4 |
| DNS | Private zones linked centrally; resolver logging on | DNS firewall / Route 53 Resolver DNS Firewall for known-bad domains | SC-20, SC-21 |

### Data

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Encryption at rest | Platform default on, customer-managed keys where policy requires | CMK with rotation, key access logged and alerted | SC-28, SC-12 |
| Storage exposure | Account-level Block Public Access (AWS), `allowBlobPublicAccess=false` (Azure), `storage.publicAccessPrevention` (GCP) | Enforced by guardrail, exceptions tracked with expiry | AC-3, SC-7 |
| Backup | Every production data store in a backup policy, vault with soft delete | Immutable / locked vaults, cross-region and cross-account copies, restore tested quarterly | CP-9, CP-10 |
| Secrets | Key Vault / Secrets Manager / Secret Manager, never in tags or user data | Rotation automated, access by identity only | IA-5(7), SC-28 |

### Workload (compute, containers, serverless)

*Numbers below are suggested defaults, tune to your environment.*

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Images | Approved base images, patched monthly | Golden image pipeline, image age alerting, IMDSv2 required (CIS AWS 5.6) | CM-2, SI-2 |
| Remote access | No public SSH/RDP; Bastion, SSM Session Manager, IAP TCP forwarding | Session recording, no inbound management ports at all | AC-17, AU-14 |
| Patching | Update Manager / SSM Patch Manager / OS Config schedule | Patch compliance reported weekly; criticals in 14 days | SI-2 |
| Serverless | Least-privilege execution roles, no secrets in env vars | Function URLs/HTTP triggers behind auth, concurrency limits set | AC-6, SC-5 |

### Detection & Response

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Audit logs | CloudTrail org trail (all regions), Azure Activity Log via diagnostic settings, GCP Admin Activity + Data Access logs where needed, all to a separate log account/subscription/project | Log storage immutable (Object Lock, immutable blob), integrity validation on | AU-2, AU-6, AU-9 |
| Native threat detection | GuardDuty, Defender for Cloud, Security Command Center enabled org-wide | Findings routed to SIEM with owner tagging, auto-remediation for top 5 | SI-4, IR-4 |
| Response access | Pre-provisioned read-only incident role for SOC | Isolation playbooks (quarantine SG/NSG, snapshot disk) tested | IR-4, IR-5 |

### Governance (risk, compliance, evidence)

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Guardrails | SCPs / Azure Policy initiative / Org Policy at the top of the hierarchy | Policy-as-code repo, tested in a sandbox OU before rollout | CM-6, CM-7 |
| Tagging | Owner, cost-centre, environment, data-class required | Deny on missing tags for new resources, nightly compliance report | CM-8, PM-5 |
| Benchmarks | CIS Foundations benchmark score tracked per platform | Exceptions logged with expiry and risk owner | CA-7, RA-5 |
| Evidence | Config/Policy compliance exports monthly | Continuous evidence feed to GRC tool | CA-2, CA-7 |

### Delivery (CI/CD, IaC, supply chain)

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Infra changes | Terraform/Bicep in git, reviewed PRs, no console changes in prod | Drift detection nightly, policy checks (OPA/Checkov) in PR | CM-3, CM-5 |
| Pipeline identity | OIDC federation to cloud, no static keys | Per-environment roles scoped to state bucket + target account | IA-5, AC-6 |
| Modules | Pinned versions from an internal registry | Modules signed/tagged, changelog, deprecation policy | SA-10, SR-4 |

### AI Systems

| Task | Floor | Senior bar | Controls |
|---|---|---|---|
| Model endpoints (Azure OpenAI / Bedrock / Vertex AI) | Private networking, key auth disabled where identity auth available, diagnostic logs on | Quota and cost alerts per endpoint, content filtering configured and documented | SC-7, AU-2 |
| Data paths | Training and grounding data stores follow the Data zone rules | Prompt/response logging policy agreed with privacy | SC-28, PT-2 |
| Agent identities | Each agent or app gets its own identity, scoped to what it calls | Tool permissions reviewed like any service principal | AC-6 |

---

## 3. Cadence calendar

| When | What | Output |
|---|---|---|
| Daily | Check native security findings (High/Critical) new in 24h; check failed backup jobs; review cost anomaly alerts | Tickets for each finding with owner |
| Daily | Read change calendar; approve/peer-review infra PRs | Reviewed PRs |
| Weekly | Patch compliance report; drift detection results; quota headroom report (>80% used) | Weekly ops note |
| Weekly | Review new public IPs, new internet-facing load balancers, new IAM users/keys | Exceptions closed or justified |
| Monthly | Privileged role review (who holds Owner / AdministratorAccess / Organization Admin); unused access key and SP secret cleanup | Review record |
| Monthly | Certificate expiry look-ahead (60 days); cost and tagging compliance report | Renewal tickets, tag fix list |
| Quarterly | Restore test for one Tier-1 system per platform; break-glass login test; CIS benchmark re-score | Test evidence, score trend |
| Quarterly | Guardrail review: new services allowed? policies out of date? | Policy PR |
| Semi-annual | DR failover test for Tier-1 workloads | DR test report |
| Annual | Landing zone architecture review; IP plan capacity review; reserved instance / savings plan renewal | Architecture decision records |

---

## 4. First 30 / 60 / 90 days

**Days 1 to 30: map and stop bleeding**
- Get read access everywhere; list every AWS account, Azure subscription, GCP project and who owns each.
- Run a CIS benchmark scan per platform (Security Hub CIS standard, Defender for Cloud regulatory compliance, SCC). Note the top 10 failures.
- Confirm audit logging is on and centralised for all three. If it is not, this is the first fix.
- Find: public storage, 0.0.0.0/0 on admin ports, root/Global Admin without MFA, access keys older than 90 days.
- Read the last 3 incidents and the last DR test (if one exists).

**Days 31 to 60: put guardrails in**
- Ship a baseline guardrail set in audit mode, then deny mode in a sandbox OU/management group.
- Write or update the network design record and IP plan.
- Get every production data store into a backup policy; run one restore.
- Move all infra pipelines to OIDC federation.

**Days 61 to 90: make it repeatable**
- Launch account/subscription vending through a PR-driven template (see `templates/account-vending-request.md`).
- Publish the tagging and cost policy; turn on deny for missing required tags on new resources.
- Run a DR failover test for one Tier-1 workload and publish the result.
- Report the metrics in section 5 for the first time and agree targets.

---

## 5. How the role is measured

*Numbers below are suggested defaults, tune to your environment.*

| Metric | Formula | Target range | Notes |
|---|---|---|---|
| Guardrail coverage | accounts/subs/projects with baseline policy set attached / total | 100% prod, ≥95% overall | Exempt sandboxes still need audit logging |
| CIS benchmark pass rate | passed controls / applicable controls, per platform | ≥90% prod, trending up | Track per control, not just total |
| Critical finding MTTR | sum(resolved_at − detected_at) / count, for Critical cloud posture findings | ≤7 days; High ≤30 days | Measure from detection, not ticket creation |
| Tag compliance | resources with all required tags / taggable resources | ≥95% | Untaggable types excluded |
| Backup coverage | prod data stores in a backup policy / prod data stores | 100% | Pair with restore success |
| Restore test success | successful restores within RTO / restore tests run (rolling 4 quarters) | 100% | A failed test is a finding, not a failure of the engineer |
| Infra change failure rate | infra changes causing incident or rollback / infra changes deployed | ≤15% | Same definition as DORA change failure rate |
| Drift rate | resources with drift from IaC / IaC-managed resources | ≤2% | Weekly snapshot |
| Long-lived credential count | active IAM user access keys + SP client secrets + SA keys older than 90 days | 0 in prod, trending down elsewhere | CIS AWS 1.14 covers key rotation |
| Cost variance | (actual − forecast) / forecast, monthly | within ±10% | Shared with FinOps |

---

## 6. RACI with neighbouring roles

R = responsible, A = accountable, C = consulted, I = informed.

| Activity | Cloud Eng | DevOps | SRE | K8s Platform | Security Eng / SOC | IAM | App team |
|---|---|---|---|---|---|---|---|
| Landing zone / org structure | A/R | C | I | C | C | C | I |
| Account/subscription vending | A/R | C | I | I | C | C | R (request) |
| Network design and IP plan | A/R | I | C | C | C | I | C |
| Guardrail policies (SCP, Azure Policy, Org Policy) | R | C | I | C | A | C | I |
| CI/CD runners and pipeline identity | C | A/R | I | C | C | C | I |
| Kubernetes clusters | C | C | C | A/R | C | I | I |
| SLOs and on-call for platform services | R | C | A | R | I | I | I |
| Backup policy and restore tests | A/R | I | C | C | I | I | C |
| DR failover test | R | C | A | R | I | I | R |
| Security finding remediation (cloud posture) | R | C | I | R | A | C | R |
| Entra / IAM Identity Center config | C | I | I | I | C | A/R | I |
| Incident response (cloud) | R | C | C | C | A | C | C |
| Certificate lifecycle (platform) | A/R | C | C | C | I | I | I |

---

## 7. Failure modes

*Numbers below are suggested defaults, tune to your environment.*

| Failure mode | Early signal | Fix |
|---|---|---|
| ClickOps in production | Drift reports growing; resources without IaC tags | Read-only console in prod; break-glass for emergencies with alert |
| Overlapping CIDRs | Peering or VPN request fails; "we'll NAT it" | Central IPAM, reject vending requests without allocated range |
| Guardrails that only warn | Audit-mode policies with thousands of non-compliant results | Fix backlog, then flip to deny in stages with a dated plan |
| Backups never restored | No restore evidence in 6 months | Quarterly restore as a calendar item with an owner |
| Owner/Admin sprawl | >5 humans with permanent Owner on a prod subscription | PIM/JIT, monthly review, remove standing access |
| Single region "for now" | Tier-1 app has no DR plan | DR plan template mandatory before prod go-live |
| Cert expiry outages | Expiry found by users | 60/30/7 day alerts, automated renewal, inventory |
| Logging gaps | Incident cannot answer "who did this" | Org-level trail and diagnostic settings enforced by policy |
| Long-lived keys in CI | Keys in pipeline variables | OIDC federation, scan repos for keys, deny key creation |

---

## 8. What good looks like

| Level | Scope | Security signal | Tells you they are ready for the next level |
|---|---|---|---|
| Junior | Executes runbooks, handles vending requests, fixes tagged findings | Never opens a port to the internet "temporarily"; asks before granting Owner | Writes a runbook that someone else can follow without questions |
| Mid | Owns a platform area (network or identity or backup) end to end; writes Terraform modules | Designs guardrails, not just follows them; spots blast radius in PR reviews | Leads a DR test; drives a guardrail from audit to deny |
| Senior | Owns the landing zone across clouds; sets standards; reviews architecture | Treats every new service as a threat model; trades off cost, risk and speed in writing | Other teams adopt their patterns without being told to |

Interview signals:
- Can explain why spokes should not peer each other and what breaks when they do.
- Knows the difference between an SCP and an IAM policy, and between Azure Policy deny and RBAC.
- Has a story about a restore that failed, and what they changed.
- Explains how CI gets cloud credentials without storing a key.

---

## 9. Files in this folder

- `cheatsheet.md`: az, aws, gcloud, PowerShell (Microsoft.Graph), terraform
- `templates/account-vending-request.md`
- `templates/network-design-record.md`
- `templates/tagging-and-cost-policy.md`
- `templates/backup-and-dr-plan.md`
- `templates/change-request.md`
- `runbooks/vm-instance-unreachable.md`
- `runbooks/quota-limit-hit.md`
- `runbooks/dr-failover-test.md`
- `runbooks/certificate-expiry.md`

References: [NIST SP 800-53 Rev 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final), [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks), [AWS Well-Architected Security Pillar](https://docs.aws.amazon.com/wellarchitected/latest/security-pillar/welcome.html), [Azure Landing Zones](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/), [Google Cloud security foundations](https://cloud.google.com/architecture/security-foundations).
