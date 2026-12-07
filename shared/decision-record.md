---
owner: <decision-driver-role>
version: 1.0
review_date: <yyyy-mm-dd>
adr_id: <ADR-nnnn>
status: <proposed|accepted|superseded by ADR-nnnn|deprecated>
date: <yyyy-mm-dd>
---

# Decision record (ADR)

Short, permanent record of a significant security or architecture decision: the context, the options, the choice, and what it costs.

Use when: the choice is expensive to reverse, sets a pattern others will copy, trades security against cost or speed, or someone will ask "why did we do it this way?" in a year. Also when an auditor needs to see that a design choice was deliberate.

> How to write one
> - One decision per ADR. One to two pages. Write it before building, update status after.
> - Never edit an accepted ADR's decision. If it changes, write a new ADR and mark the old one "superseded by".
> - Options must be real. Include "do nothing" if it was considered. At least two options.
> - Consequences list the bad along with the good. If there is no downside, the analysis is incomplete.
> - Store ADRs in the repo of the system they govern (`docs/adr/`) or a central security ADR repo, numbered in sequence.

## Context
> The forces at play: requirement, constraint, threat, deadline, cost. Facts, not opinions.

## Decision drivers
> Ranked list of what matters most for this choice.

## Options considered
| Option | Pros | Cons | Fit to drivers |
|---|---|---|---|

## Decision
> "We will ..." in one or two sentences.

## Consequences
> Positive, negative, and follow-up work. Include new risks and who owns them.

## Compliance mapping
> Controls this decision satisfies or affects, by ID.

## Revisit when
> Concrete triggers that should reopen the decision.

---

## Worked example

```
adr_id: ADR-0017  status: accepted  date: 2026-08-04
```

**Title:** Workload identity federation instead of stored cloud keys for CI/CD

**Context.** 42 pipelines deploy to AWS and Azure using long-lived access keys and service principal secrets stored as CI secrets. Two keys leaked in the past year (INC-2026-0412). Keys are rotated manually, average age 211 days. Both clouds and our CI platform support OIDC federation.

**Drivers (ranked)**
1. Remove long-lived secrets from CI.
2. Limit each pipeline to its own repo, branch, and environment.
3. Migration effort under one quarter for the platform team.
4. No added per-pipeline cost.

**Options**
| Option | Pros | Cons | Fit |
|---|---|---|---|
| A. Keep keys, automate 30-day rotation | Small change | Secrets still exist and still leak; rotation tooling to maintain | Fails 1 |
| B. Secrets manager fetch at runtime | Central audit | Still needs a bootstrap secret in CI; adds a runtime dependency | Partial 1 |
| C. OIDC federation, trust scoped to repo + branch/environment claims | No stored secret; short-lived tokens; claim conditions give per-pipeline scope | Trust policy mistakes can let other repos assume roles; needs per-cloud setup | Meets 1, 2, 4; 3 with templates |

**Decision.** We will use OIDC workload identity federation for all CI/CD access to AWS and Azure. Trust policies must pin the subject claim to a specific repo and either a protected branch or a deployment environment. Static cloud credentials in CI are banned after 2026-11-30.

**Consequences**
- Positive: no stored cloud secrets in CI; tokens live about an hour; cloud logs show which repo and workflow made each call.
- Negative: a wildcard in the subject condition would allow any repo in the org to assume the role. Mitigation: policy-as-code check fails any trust policy with a wildcard repo (owner: devops-engineer).
- Negative: pipelines that run outside the CI platform (3 legacy cron jobs) need a separate pattern; tracked in ADR-0018.
- Follow-up: detection rule for `AssumeRoleWithWebIdentity` from an unexpected subject (owner: detection-engineer).

**Compliance mapping.** NIST SP 800-53 IA-5, AC-6, SC-12; ISO/IEC 27001:2022 Annex A 5.17, 8.2; SOC 2 CC6.1.

**Revisit when** the CI platform changes, either cloud changes its federation claim format, or a federation-related incident occurs.

## Done when
- [ ] Title states the decision, not the topic.
- [ ] At least two real options, with cons for the chosen one.
- [ ] Decision is a single "We will" statement a reviewer can test against.
- [ ] Negative consequences have owners.
- [ ] Control IDs listed where the decision affects compliance.
- [ ] Status set; superseded ADRs link forward.
- [ ] Stored in the agreed ADR location with the next sequence number.
