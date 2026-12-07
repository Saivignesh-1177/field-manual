---
title: Evidence Chain of Custody
role: incident-responder
type: template
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Evidence Chain of Custody

Records every piece of evidence collected during an incident, its hash, where it lives and every hand-off.

Use when: you collect any artifact (disk snapshot, memory image, log export, mailbox export, pod spec) that may support findings, insurance claims, regulatory questions or legal action.

> Start this log at the first collection, not at the end. Hash at collection time with SHA-256. Store evidence in a write-once location (for example S3 with Object Lock in compliance mode, or Azure immutable blob storage) in an account the attacker cannot reach. Every transfer gets a row. Use UTC. If counsel has asked for privilege handling, follow their labeling instructions.

## Template

**Case ID:** <case-id>
**Evidence store:** <bucket or container URI, account or subscription>
**Retention:** <period, set by counsel or policy>

### Evidence items

| Item ID | Description | Source system | Collected by (role) | Collected at (UTC) | Method / command | SHA-256 | Storage location |
|---|---|---|---|---|---|---|---|
| E-001 | | | | | | | |

> Cloud snapshots do not have a file hash at creation. Record the snapshot ID, source volume ID and owning account. If you later export it to a raw image, hash the image and add a new row that references the snapshot.

### Transfer log

| Item ID | From (role) | To (role or party) | At (UTC) | Purpose | Hash verified (Y/N) |
|---|---|---|---|---|---|
| | | | | | |

### Integrity checks

| Date (UTC) | Item IDs checked | Result | Checked by (role) |
|---|---|---|---|
| | | | |

## Worked example

**Case ID:** IR-2026-0412
**Evidence store:** `s3://exampleco-ir-evidence/IR-2026-0412/` in security account 444455556666, Object Lock compliance mode
**Retention:** 3 years (counsel instruction)

| Item ID | Description | Source system | Collected by | Collected at (UTC) | Method / command | SHA-256 | Storage location |
|---|---|---|---|---|---|---|---|
| E-001 | EBS snapshot of root volume, instance i-0abc1234def567890 | AWS 111122223333 eu-west-1 | IR investigator | 2026-12-03 14:12 | `aws ec2 create-snapshot --volume-id vol-0aa11bb22cc33dd44` | n/a, snapshot snap-0123456789abcdef0 | Shared to 444455556666 |
| E-002 | CloudTrail lookup export for key AKIAEXAMPLEKEY000001 | AWS 111122223333 | IR investigator | 2026-12-03 14:20 | `aws cloudtrail lookup-events ... > E-002.json` | 9f2c...e41a (full hash in manifest) | s3://exampleco-ir-evidence/IR-2026-0412/E-002.json |
| E-003 | Sign-in log export for user@contoso.example, 14 days | Sentinel workspace | IR investigator | 2026-12-03 14:35 | KQL export to CSV | 41b7...0c9d | s3://exampleco-ir-evidence/IR-2026-0412/E-003.csv |
| E-004 | Raw image from E-001 | Forensic workstation | Forensics retainer | 2026-12-04 09:05 | Snapshot to volume, dd to image | 7ad0...5be2 | s3://exampleco-ir-evidence/IR-2026-0412/E-004.img |

| Item ID | From | To | At (UTC) | Purpose | Hash verified |
|---|---|---|---|---|---|
| E-001 | IR investigator | Forensics retainer (read-only share) | 2026-12-04 08:30 | Disk analysis | n/a (snapshot ID confirmed) |
| E-004 | Forensics retainer | Evidence store | 2026-12-04 09:40 | Archive | Y |

| Date | Items | Result | Checked by |
|---|---|---|---|
| 2026-12-10 | E-002, E-003, E-004 | All hashes match | IR lead |

## Done when

- [ ] Every artifact referenced in the timeline or report has an item ID here
- [ ] Every file has a SHA-256 recorded at collection time
- [ ] Every snapshot has ID, source volume and owning account
- [ ] Evidence store is write-once and outside the compromised account or tenant
- [ ] Every hand-off has a transfer row
- [ ] At least one integrity check recorded before case closure
- [ ] Retention period set and confirmed with counsel
