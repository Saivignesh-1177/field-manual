---
title: Detection Engineer cheatsheet
role: detection-engineer
type: cheatsheet
version: 1.0
owner: <detection-engineering-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Detection Engineer cheatsheet

The queries and checks a detection engineer runs most, grouped by task, each with a one-line reason.

Use when: you need a working starting query for KQL (Sentinel / Defender XDR), Sigma, CloudTrail Lake, Athena, or Splunk, or a quick pipeline health check.

> Notes: Sentinel tables use `TimeGenerated`. Defender XDR advanced hunting uses `Timestamp` for Device* tables; when the same tables are streamed into Sentinel both columns exist. Replace `<...>` placeholders. Thresholds are suggested defaults, tune to your environment: baseline before alerting.

## 1. Pipeline and source health (KQL, Sentinel)

```kql
// Why: last event per table. Anything older than its expected interval is a silent source.
union withsource=TableName isfuzzy=true *
| where TimeGenerated > ago(7d)
| summarize LastSeen = max(TimeGenerated), Events = count() by TableName
| extend HoursSilent = datetime_diff('hour', now(), LastSeen)
| order by HoursSilent desc
```

```kql
// Why: billable volume per table per day. Sudden drops are as important as spikes.
Usage
| where TimeGenerated > ago(14d) and IsBillable == true
| summarize GB = sum(Quantity) / 1024 by DataType, bin(TimeGenerated, 1d)
| order by DataType asc, TimeGenerated asc
```

```kql
// Why: p95 ingestion delay. Delay adds straight onto MTTD.
SigninLogs
| where TimeGenerated > ago(1d)
| extend Delay = ingestion_time() - TimeGenerated
| summarize p95Delay = percentile(Delay, 95), MaxDelay = max(Delay)
```

```kql
// Why: analytics rules that failed or were auto-disabled. Requires Sentinel health monitoring enabled.
SentinelHealth
| where TimeGenerated > ago(1d)
| where SentinelResourceType =~ "Analytics rule" and Status != "Success"   // docs value: "Analytics rule"
| summarize Failures = count(), arg_max(TimeGenerated, Description) by SentinelResourceName
```

## 2. Rule quality (KQL, Sentinel)

```kql
// Why: noisiest rules in the last 30 days. Start tuning at the top.
SecurityAlert
| where TimeGenerated > ago(30d)
| summarize Alerts = count(), Entities = dcount(CompromisedEntity) by AlertName, ProviderName
| top 20 by Alerts
```

```kql
// Why: false positive rate per rule from closed incident classifications.
SecurityIncident
| where TimeGenerated > ago(90d)
| summarize arg_max(TimeGenerated, *) by IncidentNumber
| where Status == "Closed"
| mv-expand AlertId = AlertIds to typeof(string)
| join kind=inner (SecurityAlert | where TimeGenerated > ago(90d) | distinct SystemAlertId, AlertName) on $left.AlertId == $right.SystemAlertId
| summarize Closed = dcount(IncidentNumber),
            FP = dcountif(IncidentNumber, Classification == "FalsePositive"),
            BTP = dcountif(IncidentNumber, Classification == "BenignPositive"),
            TP = dcountif(IncidentNumber, Classification == "TruePositive") by AlertName
| extend FPRate = round(100.0 * FP / Closed, 1)
| order by FPRate desc
```

## 3. Identity detections (KQL)

```kql
// Why: password spray (T1110.003). One IP, many users, wrong password.
SigninLogs
| where TimeGenerated > ago(1h) and ResultType == "50126"
| summarize Users = dcount(UserPrincipalName), Attempts = count() by IPAddress, bin(TimeGenerated, 10m)
| where Users >= 10
```

```kql
// Why: MFA fatigue (T1621). Repeated MFA denials or user-reported fraud for one account.
SigninLogs
| where TimeGenerated > ago(1h) and ResultType == "500121"
| summarize Denials = count(), IPs = make_set(IPAddress, 10) by UserPrincipalName, bin(TimeGenerated, 15m)
| where Denials >= 5
```

```kql
// Why: privileged directory role granted (T1098.003). Tune to your privileged role list.
AuditLogs
| where TimeGenerated > ago(1d) and OperationName == "Add member to role"
| mv-expand Prop = TargetResources[0].modifiedProperties
| where tostring(Prop.displayName) == "Role.DisplayName"
| project TimeGenerated, Role = tostring(Prop.newValue),
          Target = tostring(TargetResources[0].userPrincipalName),
          Actor = coalesce(tostring(InitiatedBy.user.userPrincipalName), tostring(InitiatedBy.app.displayName))
```

```kql
// Why: new secret or certificate on an app or service principal (T1098.001).
AuditLogs
| where TimeGenerated > ago(1d)
| where OperationName has "Certificates and secrets management" or OperationName == "Add service principal credentials"
| project TimeGenerated, OperationName, App = tostring(TargetResources[0].displayName),
          Actor = coalesce(tostring(InitiatedBy.user.userPrincipalName), tostring(InitiatedBy.app.displayName))
```

```kql
// Why: user or admin consent to an OAuth app (T1528). Join to app reputation in triage.
AuditLogs
| where TimeGenerated > ago(1d) and OperationName == "Consent to application"
| project TimeGenerated, App = tostring(TargetResources[0].displayName),
          User = tostring(InitiatedBy.user.userPrincipalName), Result
```

## 4. Azure control plane (KQL, AzureActivity)

```kql
// Why: RBAC role assignment created (T1098.003). Owner or User Access Administrator grants deserve an alert.
AzureActivity
| where TimeGenerated > ago(1d)
| where OperationNameValue =~ "MICROSOFT.AUTHORIZATION/ROLEASSIGNMENTS/WRITE"
| where ActivityStatusValue in~ ("Success", "Succeeded")
| project TimeGenerated, Caller, CallerIpAddress, SubscriptionId, ResourceGroup, Properties
```

```kql
// Why: logging tampering (T1562.008). Diagnostic settings removed.
AzureActivity
| where TimeGenerated > ago(1d)
| where OperationNameValue =~ "MICROSOFT.INSIGHTS/DIAGNOSTICSETTINGS/DELETE"
| project TimeGenerated, Caller, CallerIpAddress, _ResourceId
```

## 5. Endpoint detections (KQL, Defender XDR advanced hunting)

```kql
// Why: encoded PowerShell (T1059.001). High volume in some estates: baseline parents first.
DeviceProcessEvents
| where Timestamp > ago(1d)
| where FileName in~ ("powershell.exe", "pwsh.exe")
| where ProcessCommandLine matches regex @"(?i)\s[-/]e(c|n\w*)?\s"   // -e, -ec, -enc, -EncodedCommand and other prefixes
| project Timestamp, DeviceName, AccountName, InitiatingProcessFileName, ProcessCommandLine
```

```kql
// Why: Office app spawning a shell or LOLBin (T1204.002 then T1059).
DeviceProcessEvents
| where Timestamp > ago(1d)
| where InitiatingProcessFileName in~ ("winword.exe", "excel.exe", "powerpnt.exe", "outlook.exe")
| where FileName in~ ("cmd.exe", "powershell.exe", "pwsh.exe", "wscript.exe", "cscript.exe", "mshta.exe", "rundll32.exe", "regsvr32.exe")
| project Timestamp, DeviceName, AccountName, InitiatingProcessFileName, FileName, ProcessCommandLine
```

```kql
// Why: shadow copy deletion (T1490). Very high fidelity ransomware precursor.
DeviceProcessEvents
| where Timestamp > ago(1d)
| where (FileName =~ "vssadmin.exe" and ProcessCommandLine has_all ("delete", "shadows"))
     or (FileName =~ "wmic.exe" and ProcessCommandLine has_all ("shadowcopy", "delete"))
     or (FileName =~ "wbadmin.exe" and ProcessCommandLine has_all ("delete", "catalog"))
| project Timestamp, DeviceName, AccountName, ProcessCommandLine, InitiatingProcessFileName
```

## 6. Sigma basics

```yaml
# Why: vendor-neutral rule you can convert to KQL, SPL, and others.
title: Shadow Copy Deletion via Vssadmin
id: <uuid-v4>
status: experimental
description: Detects deletion of volume shadow copies, a common ransomware precursor.
references:
  - https://attack.mitre.org/techniques/T1490/
author: <team>
date: 2026-12-07
tags:
  - attack.impact
  - attack.t1490
logsource:
  category: process_creation
  product: windows
detection:
  selection:
    Image|endswith: '\vssadmin.exe'
    CommandLine|contains|all:
      - 'delete'
      - 'shadows'
  condition: selection
falsepositives:
  - Backup software maintenance (verify parent process)
level: high
```

| Task | Command | Why |
|---|---|---|
| Install CLI | `pipx install sigma-cli` | Converter and validator |
| Add backends | `sigma plugin install splunk` / `sigma plugin install kusto` | Targets for SPL and KQL |
| Validate rules | `sigma check rules/` | Catches schema and tag errors in CI |
| To Defender XDR KQL | `sigma convert -t kusto -p microsoft_xdr rules/shadow_copy.yml` | Pipeline maps fields to Device* tables |
| To Splunk SPL | `sigma convert -t splunk -p splunk_windows rules/shadow_copy.yml` | Pipeline maps Sysmon/Windows fields |

Modifiers worth knowing: `|contains`, `|startswith`, `|endswith`, `|all`, `|re`, `|cidr`. Conditions: `selection and not filter`, `1 of selection_*`, `all of them`.

## 7. AWS CloudTrail Lake (SQL)

Run with `aws cloudtrail start-query --query-statement "<sql>"` then `aws cloudtrail get-query-results --query-id <query-id>`.

```sql
-- Why: failed console logins (T1110). Spikes per source IP suggest guessing.
SELECT eventTime, userIdentity.arn, sourceIPAddress, errorMessage
FROM <event-data-store-id>
WHERE eventName = 'ConsoleLogin' AND errorMessage = 'Failed authentication'
  AND eventTime > '2026-12-01 00:00:00'
ORDER BY eventTime DESC
```

```sql
-- Why: root user activity. Should be near zero.
SELECT eventTime, eventName, eventSource, sourceIPAddress, userAgent
FROM <event-data-store-id>
WHERE userIdentity.type = 'Root' AND eventTime > '2026-12-01 00:00:00'
```

```sql
-- Why: logging and detection tampering (T1562.008, T1562.001).
SELECT eventTime, eventName, userIdentity.arn, sourceIPAddress, awsRegion
FROM <event-data-store-id>
WHERE eventName IN ('StopLogging', 'DeleteTrail', 'UpdateTrail', 'PutEventSelectors', 'DeleteFlowLogs', 'DeleteDetector')
  AND eventTime > '2026-12-01 00:00:00'
```

## 8. AWS Athena over CloudTrail (S3 table)

> Assumes the table created from the CloudTrail console "Create Athena table" flow (lowercase columns, `eventtime` as ISO 8601 string). Add your partition filter if the table is partitioned, or scans get expensive.

```sql
-- Why: new access keys and IAM policy changes (T1098.001, T1098.003).
SELECT eventtime, eventname, useridentity.arn, sourceipaddress, requestparameters
FROM <cloudtrail_table>
WHERE eventsource = 'iam.amazonaws.com'
  AND eventname IN ('CreateAccessKey', 'CreateUser', 'AttachUserPolicy', 'PutUserPolicy', 'AttachRolePolicy', 'UpdateAssumeRolePolicy')
  AND eventtime > '2026-12-01T00:00:00Z'
ORDER BY eventtime DESC
```

```sql
-- Why: AccessDenied burst from one principal often means enumeration with stolen keys (T1580, T1087.004).
SELECT useridentity.arn, sourceipaddress, count(*) AS denied, count(DISTINCT eventname) AS distinct_apis
FROM <cloudtrail_table>
WHERE errorcode IN ('AccessDenied', 'Client.UnauthorizedOperation')
  AND eventtime > '2026-12-06T00:00:00Z'
GROUP BY useridentity.arn, sourceipaddress
HAVING count(*) > 50
ORDER BY denied DESC
```

```sql
-- Why: S3 bucket exposure changes (T1530 setup).
SELECT eventtime, eventname, useridentity.arn, json_extract_scalar(requestparameters, '$.bucketName') AS bucket
FROM <cloudtrail_table>
WHERE eventsource = 's3.amazonaws.com' AND eventname IN ('PutBucketPolicy', 'PutBucketAcl')
  AND eventtime > '2026-12-01T00:00:00Z'
```

## 9. Splunk SPL equivalents

| KQL | SPL |
|---|---|
| `T \| where X == "a"` | `index=<idx> sourcetype=<st> X="a"` |
| `\| where TimeGenerated > ago(1d)` | `earliest=-1d` in the base search |
| `\| summarize count() by A` | `\| stats count by A` |
| `\| summarize dcount(U) by A` | `\| stats dc(U) by A` |
| `\| summarize make_set(U) by A` | `\| stats values(U) by A` |
| `\| summarize count() by bin(TimeGenerated, 10m)` | `\| bin _time span=10m \| stats count by _time` |
| `\| extend Y = ...` | `\| eval Y=...` |
| `\| project A, B` | `\| table A, B` |
| `\| top 10 by C` | `\| sort - C \| head 10` |
| `has_any ("a","b")` | `(field="*a*" OR field="*b*")` or `IN` for exact values |

AWS enumeration burst, same logic as the Athena query above:

```spl
index=<aws_idx> sourcetype=aws:cloudtrail (errorCode=AccessDenied OR errorCode=Client.UnauthorizedOperation) earliest=-24h
| stats count AS denied dc(eventName) AS distinct_apis by userIdentity.arn, sourceIPAddress
| where denied > 50
```

Encoded PowerShell via the CIM Endpoint data model (needs the data model accelerated):

```spl
| tstats count from datamodel=Endpoint.Processes
  where (Processes.process_name="powershell.exe" OR Processes.process_name="pwsh.exe") Processes.process="*-enc*"
  by Processes.dest Processes.user Processes.parent_process_name Processes.process
```

## 10. Detection-as-code quick checks

| Check | Command | Why |
|---|---|---|
| Run a query from CI | `az monitor log-analytics query -w <workspace-guid> --analytics-query "<kql>" --timespan P1D` | Validates syntax and returns rows for test assertions |
| List Sentinel analytics rules | `az rest --method get --url "https://management.azure.com/subscriptions/<subscription-id>/resourceGroups/<rg>/providers/Microsoft.OperationalInsights/workspaces/<workspace>/providers/Microsoft.SecurityInsights/alertRules?api-version=2025-09-01"` | Drift check: deployed rules vs repo |
| List open PRs touching rules | `gh pr list --json number,title,files --jq '.[] \| select(any(.files[]; .path \| startswith("detections/"))) \| "\(.number) \(.title)"'` | Review queue for detection changes |
| Validate Sigma in CI | `sigma check rules/` | Fails the build on malformed rules |

## Decision quick reference

| Question | Answer |
|---|---|
| Alert or hunt? | Alert if a true positive needs action within hours and expected volume is under ~5 per day. Otherwise schedule as a hunting query. |
| Threshold or anomaly? | Threshold when the bad pattern is well defined. Anomaly (baseline per entity) when normal varies a lot by user or host. |
| Exclude or enrich? | Enrich first (add context so analysts close faster). Exclude only a specific, verified benign pattern, with an expiry date. |
| Disable a rule? | Only with a tuning record and either a replacement rule or an accepted, documented gap. |
