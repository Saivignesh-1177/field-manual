# IAM Engineer: handbook

Purpose: what an IAM engineer owns, how the work runs week to week, and how to tell if it is working.
Use when: starting in the role, hiring for it, scoping an IAM program, or settling "who owns this access problem" arguments.

---

## 1. What the role owns

The IAM engineer owns the system that decides **who and what can do which action, on which resource, under which conditions, and for how long**, plus the evidence that the answer is still correct.

| Owns (accountable) | Builds and runs, but someone else is accountable | Does not own |
|---|---|---|
| Identity provider configuration (Entra ID, Okta), federation and SSO trust | Access reviews (GRC owns the control, IAM runs the tooling) | Business decision on who *should* have access (data or app owner) |
| Authentication policy: MFA methods, conditional access, session lifetime | HR-driven joiner/mover/leaver (HR owns the trigger, IAM owns the plumbing) | Endpoint compliance signals (endpoint team), though IAM consumes them |
| Privileged access model: PIM/JIT, break-glass, admin tiering | Cloud IAM in AWS/Azure/GCP accounts (cloud engineer co-owns resource policies) | Incident command (Detection & Response owns; IAM is a responder) |
| Role and entitlement catalogue, RBAC/ABAC design | Workload identity for pipelines (Delivery co-owns) | Application-internal authorization logic (app teams) |
| Service identity standard: managed identities, workload identity federation, secret lifetimes | Identity threat detection rules (SOC owns the rule, IAM supplies the signal and tuning) | |
| Lifecycle automation: provisioning (SCIM), deprovisioning, orphan cleanup | | |

The short version: **identity is the control plane**. Most cloud breaches in the last five years started with a valid credential. The IAM engineer's job is to make a stolen credential worth as little as possible and to make the access picture provable on any given day.

---

## 2. Zone-by-zone responsibilities

Zone names follow [shared/zones.md](../../shared/zones.md).

| Zone | IAM engineer does | Output you can point to | Framework anchors |
|---|---|---|---|
| **Identity** | Runs the IdP, CA policies, MFA, PIM, lifecycle, SSO onboarding, access reviews tooling | CA policy set in version control, PIM role settings export, JML automation logs | NIST 800-53 AC-2, IA-2, IA-5; ISO 27001:2022 A.5.15-A.5.18, A.8.5; SOC 2 CC6.1-CC6.3 |
| **Network** | Replaces network-location trust with identity + device signals; defines named locations; owns ZTNA/app proxy identity integration | Named location inventory, list of apps still relying on IP allowlists | NIST 800-53 AC-17, SC-7 (consulted) |
| **Data** | Maps data classification to groups and roles; designs access packages for sensitive data stores; supplies "who can read X" answers | Entitlement catalogue rows tagged with data class, quarterly "who can read restricted data" report | NIST 800-53 AC-3, AC-6; ISO A.5.12, A.8.3 |
| **Workload** | Sets the service identity standard: managed identity, IRSA / EKS Pod Identity, Azure workload identity, no static keys | Service identity inventory with owner, credential type, last rotation | NIST 800-53 IA-4, IA-5(1); PCI DSS 4.0.1 8.6.1-8.6.3 |
| **Detection & Response** | Feeds sign-in and audit logs to SIEM; co-writes identity detections; executes containment (revoke, disable, reset); owns break-glass monitoring | Runbooks below, log source health checks, revoke-to-contain time | NIST 800-53 AU-2, AU-6, IR-4 |
| **Governance** | Produces access evidence: review completion, terminated-user removal times, privileged inventory; maintains SoD rules | Evidence packets per audit, SoD conflict matrix | NIST 800-53 AC-2(3), AC-5, AC-6(7), PS-4, PS-5; PCI DSS 4.0.1 7.2.4, 8.2.6 |
| **Delivery** | Replaces long-lived CI secrets with OIDC federation (GitHub Actions to AWS/Azure/GCP); reviews IaC that grants IAM permissions | Federated credential inventory; policy-as-code checks on `*:*` and wildcard principals | NIST 800-53 CM-5, SA-10 (consulted) |
| **AI Systems** | Gives AI agents and model endpoints their own scoped service identities; blocks agents from inheriting user tokens beyond scope; logs agent actions to the identity trail | Agent identity register (owner, scopes, data reach, expiry) | NIST AI RMF GOVERN/MANAGE (consulted); NIST 800-53 AC-6 |

---

## 3. Cadence calendar

| Cadence | Task | Time box | Evidence produced |
|---|---|---|---|
| Daily | Review risky sign-ins and risky users queue; check break-glass sign-in alert is silent; check provisioning (SCIM) job errors | 30 min | Ticket per actioned item |
| Daily | Triage access requests older than SLA | 15 min | Request queue age |
| Weekly | Review new privileged role eligibility and permanent assignments; diff CA policies against repo | 1 h | Diff output saved to ticket |
| Weekly | Leaver reconciliation: HR terminations vs disabled accounts (IdP, AWS, SaaS with local accounts) | 1 h | Reconciliation sheet |
| Weekly | Expiring secrets and certificates (app registrations, SAML signing certs) 60-day lookahead | 30 min | Renewal tickets |
| Monthly | Stale account sweep (90 days no sign-in), orphaned service principals, unused IAM roles and keys | 2-4 h | [stale-orphaned-accounts-cleanup](runbooks/stale-orphaned-accounts-cleanup.md) record |
| Monthly | MFA coverage and method strength report; phishing-resistant method coverage for admins | 1 h | Metrics in section 5 |
| Monthly | Guest/external user review | 1 h | Removal list |
| Quarterly | Access review campaign for privileged roles and in-scope apps (SOX/PCI/SOC 2 scope) | 2-3 weeks elapsed | Campaign export, decisions, removals applied |
| Quarterly | Break-glass test: sign in, confirm alert fires, rotate if needed | 1 h | [break-glass-account-use](runbooks/break-glass-account-use.md) test record |
| Quarterly | Entitlement catalogue review with role owners | 1 day spread | Catalogue version bump |
| Semi-annual | User account review for PCI scope (PCI DSS 4.0.1 7.2.4 needs at least every six months) | 2 weeks | Review evidence |
| Annual | Re-certify role catalogue, CA design, PIM standard, service identity standard; tabletop for identity compromise ([tabletop kit](../../shared/tabletop-exercise-kit.md)) | 2-3 days | Updated standards with new review date |

---

## 4. First 30 / 60 / 90 days

### Days 1-30: see the whole picture, change nothing big
1. Get read access: Global Reader (Entra), Okta read-only admin, AWS `SecurityAudit` via Identity Center, Azure Reader at root management group.
2. Inventory: every IdP, every directory, every app with its own local accounts. Count users, guests, service principals, AWS IAM users with keys.
3. Export CA policies and PIM settings into a repo. This is your baseline.
4. Find the break-glass accounts. If there are none, or they are a named admin's second account, that is your first finding.
5. Pull MFA registration report and list admins without phishing-resistant methods.
6. Trace one leaver end to end: HR termination timestamp to last account disabled. Write the gap down.
7. Deliverable: a two-page current state with top 5 risks in the [executive risk brief](../../shared/executive-risk-brief.md) format.

### Days 31-60: fix the high-blast-radius items
1. Two break-glass accounts done properly ([runbook](runbooks/break-glass-account-use.md)).
2. Move standing Global Admin / AWS admin to PIM or Identity Center with time-bound elevation.
3. Turn on report-only CA policies for the baseline set ([CA design template](templates/conditional-access-policy-design.md)).
4. Remove or disable AWS IAM users with access keys older than 90 days that have no owner.
5. Start the entitlement catalogue for the top 10 apps by sensitivity.

### Days 61-90: make it repeatable
1. Enforce baseline CA policies after report-only review.
2. Automate leaver path from HR system to IdP with a target of under 4 hours.
3. Run the first quarterly access review campaign with real removals.
4. Publish the service identity standard and get the first two platform teams onto federation instead of keys.
5. Publish metrics from section 5 monthly.

---

## 5. How the role is measured

Targets are suggested defaults, tune to your environment.

| # | Metric | Formula | Target | Source |
|---|---|---|---|---|
| 1 | MFA coverage (members) | active member users with a registered MFA method / active member users | 100% (exceptions tracked) | Entra auth methods registration report, Okta factors |
| 2 | Phishing-resistant coverage for privileged users | privileged users with FIDO2/passkey/WHfB/cert-based auth enforced by CA / privileged users | 100% | CA policy + registration report |
| 3 | Standing privileged assignments | count of permanent active assignments to tier 0 roles (excluding break-glass) | 0 | PIM assignment export, AWS admin policy attachments |
| 4 | Leaver disable time | median and p95 of (IdP disabled timestamp minus HR termination effective timestamp) | median < 1 h, p95 < 4 h, none > 24 h | HR feed + IdP audit log |
| 5 | Stale accounts | enabled accounts with no sign-in in 90 days / enabled accounts | < 2% | signInActivity, Okta lastLogin, IAM credential report |
| 6 | Access review completion on time | review items decided by due date / total review items | 100% for in-scope apps | IGA or access review export |
| 7 | Access review revocation rate | items revoked / items reviewed | 3-15% (0% means rubber-stamping; > 20% means provisioning is broken) | same |
| 8 | Static cloud credentials | IAM users with active access keys + app registrations with client secrets | trending down quarter on quarter; 0 for new workloads | credential report, Graph app inventory |
| 9 | Access request cycle time | median (provisioned time minus request time) for catalogue items | < 1 business day standard, < 4 h priority | ticketing system |
| 10 | Revoke-to-contain time | (all sessions revoked and account disabled) minus (IAM paged) during incidents | < 15 min | incident timeline |

Report 1-5 monthly; 6-7 per campaign; 10 per incident. Dashboard definitions go in [kpi-kri-dashboard](../../shared/kpi-kri-dashboard.md).

---

## 6. RACI with neighbouring roles

R = responsible, A = accountable, C = consulted, I = informed. Full matrix format in [raci-matrix](../../shared/raci-matrix.md).

| Activity | IAM eng | Cloud eng | SOC analyst | GRC analyst | InfoSec analyst | App/data owner | HR | IT service desk |
|---|---|---|---|---|---|---|---|---|
| IdP and CA policy changes | A/R | C | C | I | I | I | | I |
| Joiner provisioning | R | | | I | | C | A | R |
| Leaver deprovisioning | A/R | R (cloud-local accounts) | I | I | | I | R (trigger) | R |
| Access review campaign | R | C | | A | | R (decisions) | | |
| Privileged access model (PIM/JIT) | A/R | R | C | C | | | | |
| Compromised account containment | R | R | A (incident lead) | I | C | I | | C |
| Service identity standard | A/R | R | | C | | C | | |
| Break-glass custody and test | A/R | | C (alert) | I | | | | |
| SSO onboarding for new app | A/R | | | C | | R | | |
| Identity detections | C | | A/R | | C | | | |
| SoD rules | R | | | A | | C | | |

---

## 7. Common failure modes

| Failure | Symptom | Fix |
|---|---|---|
| Exclusion creep in CA | Every policy excludes a "temp" group that now has 40 members | Exclusions only via [security exception](../../shared/security-exception.md) with expiry; weekly exclusion report |
| Break-glass that cannot break glass | Account excluded from MFA, password in one admin's head, never tested | Two accounts, FIDO2 keys in separate safes, quarterly test, sign-in alert |
| Rubber-stamp access reviews | 100% approve, completed in the last hour | Show last sign-in and usage per item; auto-revoke if no decision; track revocation rate |
| Role explosion | More roles than people; one role per request | Catalogue with owners, birthright vs requestable split, quarterly merge of near-duplicates |
| Leaver gaps in non-SSO apps | Disabled in IdP, still active in a SaaS admin console with local login | Catalogue flags "local account possible"; leaver checklist covers these explicitly |
| Static keys everywhere | CI secrets with AWS keys from 2021 | OIDC federation, key age KRI, block `iam:CreateAccessKey` via SCP for most principals |
| Service principals with no owner | Cannot tell if it is safe to delete | Owner required at creation; orphan sweep; disable before delete |
| PIM with no friction | Eligible role activates for 24 h with no justification | Max 4-8 h, justification + ticket, approval for tier 0 |
| Treating MFA as done | SMS and voice still allowed; admins on push without number matching | Method policy, phishing-resistant for tier 0, registration hardening via CA |
| Change without rollback | CA policy locks out the CEO on a Friday | Report-only first, what-if testing, break-glass excluded, change via [change request](../../shared/change-request.md) |

---

## 8. Expectations by level

| Area | Junior | Mid | Senior / principal |
|---|---|---|---|
| Scope | Executes JML tickets, access requests, runs scripted reports | Owns a domain (CA, PIM, SSO onboarding) end to end | Owns the identity architecture across IdPs and clouds; sets standards |
| Incident role | Runs containment commands from runbook under direction | Leads identity workstream in an incident, finds persistence (app consents, mailbox rules, new MFA methods) | Designs controls so the next incident is smaller; runs the postmortem identity section |
| Automation | Modifies existing scripts | Writes Graph/Okta/AWS automation with tests and idempotency | Designs the lifecycle system (HR to IdP to SCIM to cloud) and its failure handling |
| Design | Follows the catalogue | Proposes roles, writes CA policies, models SoD conflicts | Decides tiering model, federation topology, records choices as [ADRs](../../shared/decision-record.md) |
| Stakeholders | Service desk and requesters | App owners, cloud teams | CISO, auditors, HR leadership; says no with an alternative |
| Evidence | Pulls exports when asked | Builds repeatable evidence jobs | Makes the control continuously testable so audits are a query, not a project |

### Interview signals
- Strong: explains why token theft bypasses MFA and what controls help (token protection, compliant device, short sessions, CAE). Can describe what they would check after a confirmed account takeover beyond "reset password".
- Strong: has removed access, not only granted it. Has numbers on stale accounts or leaver time.
- Weak: thinks the IdP is the whole story; forgets local accounts, cloud IAM users, service principals, and OAuth app grants.
- Weak: proposes blocking legacy auth "on Monday" with no report-only phase or exclusion plan.

---

## 9. Files in this folder

| File | Use when |
|---|---|
| [cheatsheet.md](cheatsheet.md) | You need the command now |
| [templates/role-entitlement-catalogue.md](templates/role-entitlement-catalogue.md) | Defining roles, birthright vs requestable access, SoD |
| [templates/access-request-approval.md](templates/access-request-approval.md) | Recording a request and its approval chain |
| [templates/privileged-access-standard.md](templates/privileged-access-standard.md) | Setting PIM/JIT rules and admin tiering |
| [templates/conditional-access-policy-design.md](templates/conditional-access-policy-design.md) | Designing or changing CA policies |
| [templates/joiner-mover-leaver-process.md](templates/joiner-mover-leaver-process.md) | Defining lifecycle triggers, SLAs, and checks |
| [templates/service-identity-standard.md](templates/service-identity-standard.md) | Governing non-human identities |
| [runbooks/compromised-account.md](runbooks/compromised-account.md) | An account is confirmed or strongly suspected compromised |
| [runbooks/break-glass-account-use.md](runbooks/break-glass-account-use.md) | Normal admin access is unavailable, or quarterly test |
| [runbooks/stale-orphaned-accounts-cleanup.md](runbooks/stale-orphaned-accounts-cleanup.md) | Monthly hygiene sweep |
| [runbooks/mfa-rollout.md](runbooks/mfa-rollout.md) | Rolling out or strengthening MFA |
| [runbooks/sso-onboarding-okta-entra.md](runbooks/sso-onboarding-okta-entra.md) | Connecting a new app to Okta or Entra |

Official sources: [NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final), [NIST SP 800-63-4 suite](https://pages.nist.gov/800-63-4/) ([SP 800-63B-4 on CSRC](https://csrc.nist.gov/pubs/sp/800/63/b/4/final), final July 2025), [ISO/IEC 27001:2022](https://www.iso.org/standard/27001), [PCI DSS v4.0.1](https://www.pcisecuritystandards.org/document_library/), [Microsoft Entra docs](https://learn.microsoft.com/entra/), [Okta Management API](https://developer.okta.com/docs/api/), [AWS IAM docs](https://docs.aws.amazon.com/IAM/latest/UserGuide/).
