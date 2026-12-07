---
title: Incident Responder Handbook
role: incident-responder
type: handbook
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Incident Responder Handbook

What an incident responder owns, how the work runs week to week, and how the role is measured.

Use when: you are joining an IR function, building one, reviewing an IR program, or interviewing for the role.

## What the role owns

The incident responder takes a confirmed or probable security incident from the moment the SOC escalates it to the moment the business is back to normal and the follow-up actions are closed. That covers:

- Scoping: what is affected, since when, how the attacker got in, what they touched.
- Containment and eradication decisions, and the coordination to carry them out with platform owners.
- Evidence handling that stands up later (chain of custody, hashes, preserved logs).
- Incident command for medium and higher severity: roles, cadence, comms, decision log.
- Input to notification decisions (regulator, customer, partner). Counsel and the accountable executive decide; IR supplies facts.
- Lessons learned and making sure the actions actually close.
- Readiness: plan, playbooks, access, tooling, exercises.

Reference model: NIST SP 800-61 Rev 3 (April 2025), which places incident response inside the CSF 2.0 functions (Govern, Identify, Protect, Detect, Respond, Recover) instead of a standalone lifecycle. Official source: https://csrc.nist.gov/pubs/sp/800/61/r3/final. This handbook maps to it as follows:

| CSF 2.0 function | Where IR shows up in this folder |
|---|---|
| Govern | [templates/incident-response-plan.md](templates/incident-response-plan.md), RACI below, notification decision record |
| Identify | Asset and log inventory checks in 30/60/90, lessons learned feeding risk register |
| Protect | Pre-staged access, break-glass accounts, evidence storage |
| Detect | Hand-off from [../soc-analyst/](../soc-analyst/) and [../detection-engineer/](../detection-engineer/) |
| Respond | All runbooks, timeline, chain of custody, executive updates |
| Recover | Rebuild and restore steps in runbooks, closure criteria, lessons learned |

## Zone-by-zone responsibilities

| Zone | IR owns | IR needs from others | Typical incidents |
|---|---|---|---|
| Identity | Session revocation, credential reset sequencing, scoping of sign-ins and consent grants, break-glass usage review | Identity team executes bulk resets, conditional access changes | Account takeover, MFA fatigue, OAuth consent abuse, BEC |
| Network | Isolation decisions, egress blocks, IOC blocking requests, flow log review | Network team applies blocks, provides flow and DNS logs | C2 beaconing, exfiltration, lateral movement |
| Data | Determine what data was accessed or exfiltrated, data classification of affected stores, input to notification | Data owners confirm classification and record counts | Mass download, public bucket, ransomware with exfil |
| Workload | Host and container isolation, forensic snapshots, rebuild-vs-clean call | Platform team for snapshot, cordon, redeploy from known-good | Malware, cryptomining, container escape |
| Detection & Response | Incident command, timeline, scoping queries, new detection requests after each case | SOC triage and escalation, detection engineering builds rules | Every incident |
| Governance | Severity classification, evidence retention, notification decision record, metrics | Legal, privacy, compliance decide on notification and regulatory steps | Any incident with regulated data or contractual duty |
| Delivery | Secret rotation tracking, pipeline compromise scoping, malicious commit review | Repo and pipeline owners rotate, revert, rebuild | Leaked credentials, poisoned dependency, CI token theft |
| AI Systems | Scoping misuse of model endpoints, leaked API keys for model providers, prompt-injection driven data exposure | AI platform owners pull logs, rotate keys, disable tools | Stolen model API keys, agent tool abuse, data leaked via model output |

## Cadence

| When | Activity | Output |
|---|---|---|
| Daily | Review open incidents, check action owners, read SOC escalations from last 24h | Updated incident tracker |
| Daily (during an active Sev 1 or 2) | Status calls at the set interval, executive update, timeline update | [executive-status-update](templates/executive-status-update.md), [incident-timeline](templates/incident-timeline.md) |
| Weekly | Lessons-learned action review, check new threat intel against playbooks | Action list with dates |
| Monthly | Metrics review (table below), access test of break-glass and IR roles in each cloud | Metrics page, access test record |
| Quarterly | Tabletop exercise (rotate scenarios: ransomware, cloud takeover, BEC, insider, AI system misuse), playbook refresh | Exercise report, playbook diffs |
| Annually | Full plan review and sign-off, retainer and contact list check, technical simulation with a red or purple team | Signed [incident-response-plan](templates/incident-response-plan.md) |

## First 30 / 60 / 90 days

| Window | Goals | Done when |
|---|---|---|
| Days 1 to 30 | Get access everywhere IR needs it (cloud read roles, EDR, SIEM, email admin read, Kubernetes read). Read the last 12 months of incident records. Learn the severity matrix and who the incident commanders are. | You can run the cheatsheet queries in every tenant and account without asking for access. |
| Days 31 to 60 | Shadow then lead a Sev 3 or 4 incident end to end. Test every runbook in this folder against your environment and fix the gaps. Confirm evidence storage (write-once bucket or container) exists. | One incident closed with a full timeline and chain of custody. Runbook gap list filed. |
| Days 61 to 90 | Run a tabletop. Publish metrics baseline. Close at least three lessons-learned actions owned by other teams by chasing them. | Tabletop report shipped, metrics baseline published, IR plan updated with your fixes. |

## How the role is measured

Target ranges are suggested defaults, tune to your environment.

| Metric | Formula | Target range | Notes |
|---|---|---|---|
| MTTD (mean time to detect) | sum(detected_at minus first_malicious_activity_at) / incidents | Under 24h for Sev 1 and 2; trend down quarter on quarter | first_malicious_activity_at comes from the final timeline, not the alert |
| MTTA (mean time to acknowledge escalation) | sum(ir_ack_at minus escalated_at) / escalations | Under 15 min Sev 1, under 1h Sev 2 | Measures IR on-call, not SOC |
| MTTC (mean time to contain) | sum(contained_at minus detected_at) / incidents | Under 4h Sev 1, under 24h Sev 2 | Contained means attacker can no longer act, not that cleanup is done |
| MTTR (mean time to recover) | sum(recovered_at minus detected_at) / incidents | Under 72h Sev 1 for cloud identity cases; ransomware varies, track separately | Recovered means business service restored to normal |
| Lessons-learned completion | lessons_learned_held / incidents Sev 1 to 3 closed | 100% within 10 business days | |
| Action closure rate | actions_closed_by_due_date / actions_due | 80% or higher | The metric that tells you whether IR changes anything |
| Repeat incident rate | incidents_with_same_root_cause_in_12_months / incidents | Under 10% | High value means actions are cosmetic |
| Evidence completeness | incidents_with_chain_of_custody_and_timeline / incidents Sev 1 to 2 | 100% | Audited quarterly |
| Severity accuracy | incidents_not_reclassified_after_24h / incidents | 85% or higher | Big drift means the severity matrix is unclear |
| Exercise coverage | playbooks_exercised_in_12_months / playbooks | 100% | |

## RACI with neighbouring roles

R = responsible, A = accountable, C = consulted, I = informed.

| Activity | Incident responder | SOC analyst | Detection engineer | Vuln mgmt engineer | Platform / cloud owner | Legal / privacy | Exec sponsor |
|---|---|---|---|---|---|---|---|
| Alert triage | I | R/A | C | | | | |
| Declare incident and set severity | R/A | R | I | | C | I | I |
| Scoping and investigation | R/A | C | C | C | C | | |
| Containment actions | A | C | | | R | | I |
| Evidence preservation | R/A | C | | | R | C | |
| Notification decision | C | | | | | R/A (counsel) | A (business) |
| Executive updates | R | | | | C | C | A |
| New detections from incident | C | C | R/A | | | | |
| Patching root cause vulnerability | C | | | R/A | R | | I |
| Lessons learned | R/A | C | C | C | C | C | I |

## Common failure modes

| Failure | What it looks like | Fix |
|---|---|---|
| Containment before preservation | Instance terminated, disk gone, no memory image | Snapshot and export first; runbooks enforce order |
| Rotating one credential, not the set | Attacker returns with a second key or a refresh token | Revoke sessions, rotate every credential the identity could reach, review new app consents and keys |
| No single incident commander | Three people giving conflicting instructions on the bridge | Name the IC in the first 10 minutes, write it in the channel topic |
| Timeline built at the end from memory | Gaps, wrong order, no source | Record each fact with UTC time and source as you go |
| Severity inflation or deflation | Everything is Sev 1, or nothing is | Use the matrix in the plan; reclassify openly and log why |
| Lessons learned with no owners | Same incident in six months | Every action has an owner, a due date and a ticket |
| Talking in the compromised channel | Attacker reads the incident chat in the compromised tenant | Out-of-band comms channel defined in the plan |
| Treating notification as IR's call | Responder promises a customer something legal has not approved | IR supplies facts; counsel decides; use the decision record |

## Expectations by level

| Level | Scope | Signals of doing well |
|---|---|---|
| Junior | Runs runbook steps under direction, collects evidence, keeps timeline, runs scoping queries | Evidence is clean and hashed, timeline is accurate, asks before destructive actions |
| Mid | Leads Sev 3 and 4, investigator on Sev 1 and 2, writes lessons learned, updates playbooks | Correct scoping without hand-holding, containment that holds, actions that get closed |
| Senior | Incident commander for Sev 1 and 2, owns the IR plan, runs exercises, briefs executives and counsel | Calm command, clear decisions with logged rationale, program metrics improving year on year |

## Interview signals

- Asks "what do we preserve first" before "what do we block".
- Knows the difference between disabling a user and revoking their sessions and tokens, in both AWS and Entra ID.
- Can explain why you rotate a leaked key before rewriting git history.
- Gives a severity decision with the criteria behind it, not a feeling.
- Has a story about a lessons-learned action they personally chased to closure.
- Red flag: wants to wipe and rebuild before scoping.

## Folder contents

| File | Purpose |
|---|---|
| [cheatsheet.md](cheatsheet.md) | Scoping and containment commands on one page |
| [templates/incident-response-plan.md](templates/incident-response-plan.md) | Roles, severity matrix, comms |
| [templates/evidence-chain-of-custody.md](templates/evidence-chain-of-custody.md) | Evidence log |
| [templates/incident-timeline.md](templates/incident-timeline.md) | Fact timeline |
| [templates/executive-status-update.md](templates/executive-status-update.md) | Leadership update |
| [templates/notification-decision-record.md](templates/notification-decision-record.md) | Regulator and customer notification decision input (not legal advice) |
| [templates/lessons-learned.md](templates/lessons-learned.md) | Post-incident review |
| [runbooks/ransomware-first-hour.md](runbooks/ransomware-first-hour.md) | First 60 minutes of ransomware |
| [runbooks/cloud-account-compromise.md](runbooks/cloud-account-compromise.md) | AWS and Azure identity compromise |
| [runbooks/business-email-compromise.md](runbooks/business-email-compromise.md) | BEC in Microsoft 365 |
| [runbooks/leaked-credentials-public-repo.md](runbooks/leaked-credentials-public-repo.md) | Secret pushed to a public repo |
| [runbooks/compromised-kubernetes-workload.md](runbooks/compromised-kubernetes-workload.md) | Malicious or hijacked pod |
