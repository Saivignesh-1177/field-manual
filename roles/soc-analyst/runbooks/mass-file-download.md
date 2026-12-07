---
title: Mass File Download
role: soc-analyst
type: runbook
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Mass File Download

Decide whether a spike in file downloads from SharePoint, OneDrive or S3 is normal work, an insider taking data, or an attacker using a compromised identity.

Use when: a mass download, unusual file access or data exfiltration alert fires for a user or cloud identity. ATT&CK: T1530 (data from cloud storage), possibly T1567 (exfiltration over web service).

## Trigger

Defender for Cloud Apps, Purview or Sentinel alert on download volume; GuardDuty S3 finding; DLP alert.

## Preconditions

- Read access to OfficeActivity and CloudAppEvents; for AWS, S3 data events in a trail or a CloudTrail Lake event data store (management-event lookup does not show object reads).
- HR and legal contact path for insider cases. Insider cases are confidential: do not message the user or their team.

## Steps

1. Open a triage record. Mark it restricted if the user is an employee and there is no sign of external compromise.

2. Volume compared with the user's own baseline.
```kql
OfficeActivity
| where TimeGenerated > ago(30d)
| where UserId =~ "<upn>"
| where Operation in ("FileDownloaded", "FileSyncDownloadedFull")
| summarize Files = count() by Day = bin(TimeGenerated, 1d)
| sort by Day asc
```

3. Detail for the spike window: what, from where, which IP.
```kql
OfficeActivity
| where TimeGenerated between (datetime(<start>) .. datetime(<end>))
| where UserId =~ "<upn>"
| where Operation in ("FileDownloaded", "FileSyncDownloadedFull")
| summarize Files = count(), Sample = make_set(SourceFileName, 25) by Site_Url, ClientIP
| sort by Files desc
```

4. Was the session the real user? Run step 2 of [impossible-travel-suspicious-signin](impossible-travel-suspicious-signin.md) for the spike window and compare IPs with step 3. A download IP that is not in the user's sign-in history, or a hosting IP, points to account compromise: switch to that runbook.

5. Other exfil paths in the same window.
```kql
OfficeActivity
| where TimeGenerated between (datetime(<start>) .. datetime(<end>))
| where UserId =~ "<upn>"
| where Operation in ("AnonymousLinkCreated", "SharingInvitationCreated", "AddedToSecureLink", "FileUploaded")
| project TimeGenerated, Operation, SourceFileName, Site_Url, ClientIP
```
On a managed device, check copies to USB or personal cloud sync:
```kql
DeviceFileEvents
| where Timestamp between (datetime(<start>) .. datetime(<end>))
| where InitiatingProcessAccountUpn =~ "<upn>"
| where FolderPath matches regex @"^[D-Z]:\\" or InitiatingProcessFileName in~ ("rclone.exe", "megasync.exe")
| summarize Files = count() by DeviceName, InitiatingProcessFileName, Drive = substring(FolderPath, 0, 3)
```

6. AWS S3 variant (identity is an IAM user or role). Using CloudTrail Lake:
```bash
aws cloudtrail start-query --query-statement "SELECT eventTime, sourceIPAddress, userIdentity.arn, element_at(requestParameters,'bucketName') AS bucket, element_at(requestParameters,'key') AS objkey FROM <event-data-store-id> WHERE eventName = 'GetObject' AND userIdentity.arn = '<principal-arn>' AND eventTime > '<yyyy-mm-dd hh:mm:ss>' ORDER BY eventTime"
aws cloudtrail get-query-results --query-id <query-id>
```
Count objects per bucket and compare with the identity's normal pattern; check `sourceIPAddress` against your VPC endpoints and NAT IPs.

7. Decide.

| Finding | Verdict | Action |
|---|---|---|
| Known IP and device, matches project or migration, manager confirms | Benign true positive | Close, tuning feedback |
| Foreign IP or unknown device | True positive, compromise | Identity runbook containment, escalate |
| Real user, unusual scope, resignation or notice period, personal destinations | Possible insider | Do not contain or contact; escalate to SOC lead for HR and legal routing |
| AWS principal from unknown IP | True positive | Escalate; IR rotates keys (see [cloud-privilege-escalation](cloud-privilege-escalation.md) step 7 for key deactivation) |

8. For external compromise, contain with `Revoke-MgUserSignInSession -UserId <upn>` and remove any anonymous links created in the window (site owner or SharePoint admin removes them; record the link list first).

## Verification

- No further download events from the suspect IP after containment.
- Anonymous links created in the window are listed and removed.

## Rollback

Session revocation needs no rollback. Restore sharing links only if the data owner asks and confirms the recipients.

## Evidence to keep

- Baseline chart data (step 2), file list (step 3), sharing and device events (step 5), S3 query results (step 6).
- For insider cases, keep everything in the restricted case folder with access limited to the SOC lead and IR.

## Escalate when

- Labelled confidential or regulated data is in the file list.
- Any sign of external compromise or insider behaviour.
- Volume above 1,000 files or 5 GB in an hour, regardless of verdict confidence (suggested default, tune to your environment).
