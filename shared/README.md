---
owner: Field Manual maintainers
version: 1.0
review_date: 2027-06-01
---

# Shared templates

Cross-role templates every role in this manual uses. Role folders link here instead of keeping their own copies.

Use when: you need a standard artifact that more than one team will read, sign, or audit.

| File | What it is | Typical owner | Typical trigger |
|---|---|---|---|
| [zones.md](zones.md) | Map of the 8 zones and which role owns, contributes, or is consulted | Security leadership | Onboarding, org design, "who owns this?" |
| [incident-postmortem.md](incident-postmortem.md) | Blameless post-incident review with timeline, causes, actions | Incident commander | Any SEV1/SEV2, or SEV3 with a repeat cause |
| [threat-model.md](threat-model.md) | STRIDE per element plus attack tree | System owner with security-engineer or cloud-security-engineer | New system, major change, new trust boundary |
| [raci-matrix.md](raci-matrix.md) | Who is Responsible, Accountable, Consulted, Informed | Program owner | New process, reorg, audit finding on ownership |
| [change-request.md](change-request.md) | Security-relevant change with risk, test, rollback | Change implementer | Change to production, identity, network, or data controls |
| [security-exception.md](security-exception.md) | Time-boxed deviation from a policy or standard | Requesting team, approved by risk owner | A control cannot be met by its deadline |
| [decision-record.md](decision-record.md) | Architecture/security decision record (ADR) | Decision driver | A choice that is hard to reverse or will be questioned later |
| [tabletop-exercise-kit.md](tabletop-exercise-kit.md) | Scenario, injects, facilitator guide, scoring | Incident response lead | Quarterly exercise, new playbook, audit requirement |
| [on-call-handoff.md](on-call-handoff.md) | Shift or rotation handoff | Outgoing on-call | Every shift change |
| [project-security-review.md](project-security-review.md) | Security sign-off for a project or launch | Security partner for the project | Design review, pre-launch gate |
| [kpi-kri-dashboard.md](kpi-kri-dashboard.md) | Metric definitions with formulas, sources, thresholds | Security program manager / GRC | Building or auditing a security dashboard |
| [executive-risk-brief.md](executive-risk-brief.md) | One-page risk brief for executives or the board | CISO office / GRC | Monthly/quarterly report, a risk that needs a decision |

## Conventions
- Front-matter on every filled copy: owner, version, review date. Update `version` on every material change.
- Severity scale used across templates: SEV1 (critical) to SEV4 (low). Risk scale: 1 to 25 (likelihood 1-5 x impact 1-5), matching the GRC risk register in `roles/grc-analyst/templates/`.
- Zone names are fixed: Identity, Network, Data, Workload, Detection & Response, Governance, Delivery, AI Systems.
- Store filled copies where your evidence lives (GRC tool, wiki, repo). Keep the file name pattern `<template>-<yyyy-mm-dd>-<short-slug>.md`.
