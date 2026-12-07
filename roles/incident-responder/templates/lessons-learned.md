---
title: Lessons Learned Review
role: incident-responder
type: template
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Lessons Learned Review

Turns an incident into a short list of owned, dated changes that stop it happening again or make it cheaper next time.

Use when: within 10 business days of closing any Sev 1, 2 or 3 incident, and after every exercise.

> Blameless: describe systems and decisions, not people. Ask "what made this possible" and "what made this slow", not "who". Every action needs an owner role, a due date and a ticket. Prefer one action that removes a class of problem over five that patch symptoms. Feed detections to [../../detection-engineer/](../../detection-engineer/) and root-cause vulnerabilities to [../../vulnerability-management-engineer/](../../vulnerability-management-engineer/).

## Template

**Case ID:** <case-id> | **Severity:** <final> | **Review date:** <yyyy-mm-dd>
**Attendees (roles):** <list>

### 1. Summary
<Three to five sentences: what happened, impact, how it ended.>

### 2. Metrics
| Measure | Value |
|---|---|
| Time to detect (detected minus first malicious) | |
| Time to contain (contained minus detected) | |
| Time to recover (recovered minus detected) | |
| Detection source (alert, user report, third party) | |

### 3. Root cause and contributing factors
| Factor | Type (root / contributing) | Zone |
|---|---|---|
| | | |

### 4. What worked
- 

### 5. What slowed us down
- 

### 6. Detection gaps
| Attacker action | ATT&CK | Was it detected? | Proposed detection |
|---|---|---|---|
| | | | |

### 7. Actions
| ID | Action | Type (prevent / detect / respond / recover) | Owner (role) | Due | Ticket | Status |
|---|---|---|---|---|---|---|
| | | | | | | |

## Worked example

**Case ID:** IR-2026-0412 | **Severity:** Sev 2 | **Review date:** 2026-12-11
**Attendees:** IR lead, IR investigator, SOC shift lead, platform lead, detection engineer, AppSec lead

### 1. Summary
A long-lived AWS access key for the CI user was committed to a public fork of an internal repository. Thirty-seven hours later an attacker used it to create a backdoor IAM user and run GPU instances for mining. GuardDuty alerted after 15 hours of misuse; containment took 70 minutes from detection. No data was accessed; cost impact about 1,900 USD.

### 2. Metrics
| Measure | Value |
|---|---|
| Time to detect | 14h 44m |
| Time to contain | 1h 10m |
| Time to recover | 26h 29m |
| Detection source | GuardDuty alert |

### 3. Root cause and contributing factors
| Factor | Type | Zone |
|---|---|---|
| CI used a long-lived IAM user key instead of OIDC federation | Root | Delivery |
| Secret scanning alert on the fork was sent to an unmonitored mailbox | Contributing | Detection & Response |
| No alert on `CreateUser` from a CI principal | Contributing | Detection & Response |
| `ci-deployer` had `iam:CreateUser` it never needed | Contributing | Identity |

### 4. What worked
- Snapshot-first order kept the miner binary for scoping.
- Deny-all on the user contained in one command and was reversible.

### 5. What slowed us down
- 25 minutes to find who could grant IR write access in the account.
- S3 data events were enabled only on some buckets; data access check took 10 hours.

### 6. Detection gaps
| Attacker action | ATT&CK | Detected? | Proposed detection |
|---|---|---|---|
| Use of key from new ASN | T1078.004 | No | Alert on CI principals calling from outside CI egress ranges |
| Create IAM user | T1136.003 | No | Alert on `CreateUser` or `CreateAccessKey` by non-admin automation principals |
| GPU instance launch | T1496 | Yes (late) | Keep; add SCP restricting GPU instance families |

### 7. Actions
| ID | Action | Type | Owner | Due | Ticket | Status |
|---|---|---|---|---|---|---|
| LL-1 | Replace all CI IAM user keys with GitHub OIDC roles | Prevent | Platform lead | 2027-01-15 | PLAT-881 | Open |
| LL-2 | Route secret scanning alerts to SOC queue | Detect | AppSec lead | 2026-12-18 | SEC-412 | Open |
| LL-3 | Two new detections from section 6 | Detect | Detection engineer | 2026-12-31 | DET-207 | Open |
| LL-4 | Pre-provision IR break-glass role in every account | Respond | Cloud security lead | 2027-01-10 | SEC-413 | Open |
| LL-5 | Enable S3 data events for buckets tagged confidential or higher | Detect | Cloud security lead | 2027-01-31 | SEC-414 | Open |

## Done when

- [ ] Held within 10 business days of closure
- [ ] Written blameless; no individual named or implied
- [ ] Root cause stated as a system or process condition
- [ ] Every action has owner role, due date and ticket
- [ ] Detection gaps handed to detection engineering with ATT&CK IDs
- [ ] Action status reviewed weekly until all closed; closure rate reported in monthly metrics
