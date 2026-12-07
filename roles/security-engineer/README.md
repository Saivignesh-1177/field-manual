# Security Engineer (product and application security)

Handbook for the engineer who makes the software the company ships secure: design reviews, threat models, secure SDLC tooling, code review, testing, and vulnerability handling for product code.
Use when: you are starting in the role, defining an AppSec program, planning a quarter, or deciding who owns a software security problem.

## What the role owns

- Secure design reviews and threat models for new features and services.
- Security requirements that engineering teams build against ([template](templates/feature-security-requirements.md)).
- The secure SDLC toolchain: SAST, SCA, secret scanning, DAST, IaC scanning in CI, with tuning and triage rules.
- Code review for security-sensitive changes (auth, crypto, payments, file handling, deserialization).
- External testing: penetration test scoping and follow-up; bug bounty / vulnerability disclosure intake for product issues.
- Product vulnerability response: CVE in dependencies, reported bugs, fixes and advisories.
- Developer enablement: secure defaults in frameworks, paved-road libraries, training tied to real findings.

You do not own: cloud landing zone ([cloud security engineer](../cloud-security-engineer/README.md)), enterprise vulnerability scanning of hosts ([vulnerability management engineer](../vulnerability-management-engineer/README.md)), CI platform operation ([DevOps engineer](../devops-engineer/README.md)), AI-specific threat modelling ([AI security engineer](../ai-security-engineer/README.md)). You plug into each.

## Reference frameworks
| Framework | Use |
|---|---|
| OWASP ASVS 5.0 | Requirement source per feature and verification level (L1-L3) |
| OWASP Top 10:2025, API Security Top 10 2023 | Finding categories and training themes |
| CWE | Root cause IDs on every finding |
| NIST SP 800-218 (SSDF) | SDLC practice mapping (PO, PS, PW, RV) |
| NIST SP 800-53 Rev 5 | SA-8, SA-11, SA-15, RA-5, SI-2, SR-3 |
| OWASP SAMM | Program maturity self-assessment |
| CVSS 4.0, EPSS, CISA KEV | Vulnerability prioritization |

## Zone-by-zone responsibilities

### Identity
| Responsibility | What you do | Refs |
|---|---|---|
| Authentication in product | Review login, MFA, session, token handling; prefer platform IdP / OIDC libraries | ASVS 5.0 V6, V7, V9, V10; IA-2, IA-8 |
| Authorization | Central authz layer, deny by default, object-level checks; test for IDOR | ASVS V8; CWE-639, CWE-862, CWE-863; API1, API5 |
| Service-to-service identity | mTLS or workload identity tokens, no shared static secrets | IA-9 |

### Network
| Responsibility | What you do | Refs |
|---|---|---|
| Entry points | Every public endpoint inventoried with auth requirement and rate limits | API9; SC-7 |
| SSRF defence | Outbound fetch through allow-listed egress; block metadata IPs | CWE-918; API7 |
| TLS and headers | HSTS, secure cookies, CSP for web apps | ASVS V3, V12; SC-8 |

### Data
| Responsibility | What you do | Refs |
|---|---|---|
| Sensitive data handling | Classify fields in data model; encrypt / tokenize where required; minimize logs | ASVS V14; SC-28 |
| Crypto | Approved libraries only, no custom crypto, key management via platform | ASVS V11; CWE-327; SC-13 |
| Secrets | No secrets in code; secret scanning with push protection | CWE-798; IA-5 |

### Workload (compute, containers, serverless)
| Responsibility | What you do | Refs |
|---|---|---|
| Container images | Minimal base, non-root, image scanning gate | CM-7, RA-5 |
| Runtime config | Secure defaults in service templates (debug off, error handling) | ASVS V13, V16; CWE-209 |
| Input handling | Validation and output encoding in framework, not per endpoint | ASVS V1, V2; CWE-79, CWE-89; SI-10 |

### Detection & Response
| Responsibility | What you do | Refs |
|---|---|---|
| Security logging in app | Auth events, authz failures, admin actions logged with user and request IDs | ASVS V16; AU-2, AU-3 |
| Product vuln response | Triage reported issues, fix, advisory, CVE where applicable ([template](templates/vulnerability-disclosure-handling.md)) | RA-5(11), SI-2; SSDF RV.1-RV.3 |
| App incident support | Help SOC reproduce exploitation, write detections for app abuse | IR-4 |

### Governance (risk, compliance, evidence)
| Responsibility | What you do | Refs |
|---|---|---|
| SDLC policy | Which checks are mandatory per risk tier | SSDF PO.1; SA-15 |
| Evidence | Scan results, review records, pentest reports kept per release | SA-11; SSDF PO.4 |
| Risk acceptance | Findings not fixed within SLA go through exception | RA-7, CA-5 |

### Delivery (CI/CD, IaC, supply chain)
| Responsibility | What you do | Refs |
|---|---|---|
| CI security gates | SAST, SCA, secrets, IaC, container scans; block on agreed severity | SA-11; SSDF PW.7, PW.8 |
| Dependency hygiene | Lockfiles, pinned actions by SHA, Dependabot / Renovate, SBOM | SR-3, SR-4; SSDF PS.3 |
| Build integrity | Protected branches, required reviews, signed artifacts, provenance (SLSA) | CM-5, SR-11; SSDF PS.1, PS.2 |

### AI Systems
| Responsibility | What you do | Refs |
|---|---|---|
| LLM features in product | Ensure AI threat model exists; treat model output as untrusted input in code review | OWASP LLM05 |
| AI-written code | Same review and scanning gates; watch for hallucinated packages (slopsquatting) | SR-3 |

## Cadence

| When | Task |
|---|---|
| Daily | Triage new critical / high from SAST, SCA, secret scanning; answer design questions in the security channel; review security-tagged PRs. |
| Weekly | Design reviews for upcoming features; triage queue SLA check; office hours for developers. |
| Monthly | Metrics review; tune noisy rules; review dependency SLA breaches; one training session from recent real findings. |
| Quarterly | Threat model refresh for top services; pentest of one critical surface; SAMM-style maturity check on one practice; tabletop the [secret committed to git](runbooks/secret-committed-to-git.md) runbook. |
| Annual | Full external pentest; disclosure program review; re-baseline requirements to current ASVS; SDLC policy update. |

## First 30 / 60 / 90 days

| Window | Goals | Evidence |
|---|---|---|
| 0-30 | Inventory repos, services, owners, languages, internet-facing surfaces. Check which scanners run where and who reads results. Read the last pentest and open findings. Meet 5 tech leads. | Service inventory with risk tier, tooling coverage map |
| 31-60 | Turn on secret scanning with push protection org-wide. SCA alerts routed to owners. Pick SAST ruleset and run in report-only on top 10 repos ([rollout runbook](runbooks/sast-dast-rollout.md)). Start design review intake. | Coverage numbers, triage SLAs agreed |
| 61-90 | First threat models for 2 critical services. Gate blocking on critical secrets and critical SCA with fix available. Publish security requirements template. Run a disclosure-handling dry run. | Threat models, CI gate, published templates |

## Metrics

Targets and SLAs below are a suggested default, tune to your environment.

| Metric | Formula | Target range | Notes |
|---|---|---|---|
| Scanner coverage | Active repos with SAST + SCA + secret scanning on default branch / active repos | > 95% | Active = commit in last 90 days |
| Critical / high vuln SLA adherence | Findings fixed within SLA / findings due in period | > 90% | SLA suggestion: critical 7 d (KEV or exploited: 72 h), high 30 d |
| Mean time to remediate (MTTR) critical | Sum(fix merged - detected) / count | < 7 days | Use detected time from tool |
| SAST true positive rate | Confirmed findings / triaged findings | > 60% for blocking rules | Rules below 30% get tuned or removed |
| Secrets pushed | Secrets blocked by push protection + secrets detected after push, per month | Detected-after-push trending to 0 | Block count rising early is fine |
| Design review coverage | High-risk features with design review before build / high-risk features shipped | > 90% | Risk tier from requirements template |
| Escaped vulnerabilities | Vulns found in prod by pentest / bounty / incidents per quarter, by CWE | Trending down; no repeat CWE in same service | Repeat CWE means a missing paved road |
| Dependency freshness | Direct dependencies more than 1 major version behind / direct dependencies | < 15% | Old majors stop getting fixes |
| Disclosure response time | Median time from report to first human response | < 3 business days | Publish this target in security.txt policy |

## RACI with neighbouring roles

| Activity | Security eng | Dev team | [DevOps engineer](../devops-engineer/README.md) | [Vuln mgmt engineer](../vulnerability-management-engineer/README.md) | [AI security eng](../ai-security-engineer/README.md) | [GRC analyst](../grc-analyst/README.md) |
|---|---|---|---|---|---|---|
| Secure design review / threat model | A/R | R (input) | C | I | C (AI features) | I |
| Security requirements per feature | A/R | C | I | I | C | I |
| SAST / SCA / secret scanning config | A/R | I | R (pipeline) | C | I | I |
| Fixing code findings | C | A/R | I | I | I | I |
| Dependency CVE response | R (triage) | A/R (fix) | C | C | I | I |
| Host / image CVE program | C | I | C | A/R | I | I |
| Pentest scoping and follow-up | A/R | C | C | C | C | I |
| Vulnerability disclosure handling | A/R | R (fix) | I | C | C | I |
| SDLC policy and evidence | R | I | C | I | I | A |

## Failure modes

| Failure | Symptom | Fix |
|---|---|---|
| Scanner flood | Thousands of SAST findings, developers ignore the tab | Start with a small high-confidence ruleset, block only on new findings (baseline), grow by evidence |
| Review as gate at the end | Security sees designs a week before launch | Intake at design time with a risk-tier question in the feature template |
| Findings without root cause | Same IDOR in 5 services | Paved road: shared authz middleware; track CWE repeats |
| Pentest as checkbox | Same scope every year, findings re-appear | Scope from threat model; retest; turn findings into tests |
| Secrets "fixed" by deleting the file | Secret still valid, still in history | Rotate first, always ([runbook](runbooks/secret-committed-to-git.md)) |
| SLA without priority signal | Every CVSS 7+ treated the same | Reachability, EPSS, KEV and exposure decide order |
| Hero AppSec | One person reviews all PRs | Security champions per team, review checklists, CODEOWNERS for sensitive paths |

## What good looks like

| Level | Signals |
|---|---|
| Junior | Triages SAST / SCA findings correctly with CWE and evidence; reproduces common web bugs; follows the secret and CVE runbooks; writes clear fix guidance with code. |
| Mid | Runs design reviews and STRIDE threat models independently; writes custom semgrep rules for the codebase's patterns; tunes a scanner rollout; scopes and manages a pentest. |
| Senior | Designs the paved roads (authz library, secure defaults) that remove bug classes; sets SDLC policy by risk tier; handles a public vulnerability disclosure end to end with advisory and CVE; measures program outcomes with escaped-vuln data. |

## Interview signals
- Given an endpoint, asks "whose object is this?" before talking about injection.
- Explains how they would cut SAST noise without losing coverage.
- Knows why rotating comes before history rewriting for leaked secrets.
- Can write a semgrep rule or explain one line by line.

## Files in this folder
- [cheatsheet.md](cheatsheet.md)
- Templates: [secure design review](templates/secure-design-review.md) · [STRIDE threat model](templates/threat-model-stride.md) · [pentest scope and RoE](templates/pentest-scope-rules-of-engagement.md) · [vulnerability disclosure handling](templates/vulnerability-disclosure-handling.md) · [secure code review checklist](templates/secure-code-review-checklist.md) · [feature security requirements](templates/feature-security-requirements.md)
- Runbooks: [dependency CVE response](runbooks/dependency-cve-response.md) · [secret committed to git](runbooks/secret-committed-to-git.md) · [SAST / DAST rollout](runbooks/sast-dast-rollout.md)

## References
- OWASP ASVS: https://owasp.org/www-project-application-security-verification-standard/
- OWASP Top 10: https://owasp.org/Top10/
- OWASP API Security Top 10: https://owasp.org/API-Security/
- NIST SP 800-218 SSDF: https://csrc.nist.gov/pubs/sp/800/218/final
- CWE: https://cwe.mitre.org/
- FIRST CVSS 4.0 and EPSS: https://www.first.org/cvss/ , https://www.first.org/epss/
- CISA KEV: https://www.cisa.gov/known-exploited-vulnerabilities-catalog
