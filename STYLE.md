# Field Manual: house style (for contributors and builders)

Audience: anyone from day-one analyst to principal engineer. Every page must be usable at 2 a.m. during an incident and good enough that a senior person keeps it open.

## Structure per role (roles/<role-slug>/)
- README.md            Handbook: what the role owns, zone-by-zone responsibilities, cadence (daily/weekly/monthly/quarterly/annual), first 30/60/90 days, how the role is measured (metrics with formulas), interfaces (RACI with other roles), common failure modes, interview signals.
- cheatsheet.md        One dense page: the commands, queries, checks and decisions used most. Grouped by task, each line copy-paste ready, with a one-line "why".
- templates/*.md       Fill-in templates with front-matter (owner, version, review date), instructions in > blockquotes, worked example section, and a "done when" checklist.
- runbooks/*.md        Step-by-step procedures: trigger, preconditions, steps with exact commands, verification, rollback, evidence to keep.

## Zones (use these exact names everywhere)
Identity · Network · Data · Workload (compute, containers, serverless) · Detection & Response · Governance (risk, compliance, evidence) · Delivery (CI/CD, IaC, supply chain) · AI Systems

## Rules
- Original writing only. Do not paste text from CIS, NIST, vendor docs or books. Cite control IDs (e.g. NIST SP 800-53 AC-2, CIS AWS 1.4) and link to the official source.
- Every command must be real and current (late 2026). Prefer: az CLI, aws CLI v2, kubectl, terraform, PowerShell (Microsoft.Graph module, not deprecated AzureAD/MSOnline), KQL for Sentinel/Defender, gh CLI. If unsure a flag exists, leave it out. Mark anything destructive with ⚠️ and give the dry-run form first.
- Use placeholders like <subscription-id>, <account-id>, <tenant>, never real values.
- Plain, direct engineer voice. No filler, no AI-tell words (comprehensive, robust, leverage, delve, seamless, cutting-edge, empower), no em-dashes.
- Tables for decisions, numbered steps for procedures, checklists for reviews.
- Each file starts with a one-line purpose and "Use when:".
- No personal names, employers or emails anywhere.
