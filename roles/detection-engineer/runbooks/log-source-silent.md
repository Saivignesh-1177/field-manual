---
title: Log source went silent
role: detection-engineer
type: runbook
version: 1.0
owner: <detection-engineering-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Log source went silent

Find out why a log source stopped arriving, restore it, backfill what you can, and measure the detection blind window.

Use when: a silent-source alert fires, a table's volume drops sharply, or an analyst says "there is no data for this user/host/account".

## Trigger

- Silent-source rule fires (query below), or daily volume falls more than 50% below the 7-day median.
- SentinelHealth reports a data connector failure.
- Investigation finds a gap in a table that should have data.

Silent-source rule (schedule hourly, tier 1 sources):

```kql
let expected = datatable(TableName: string, MaxSilenceMinutes: int) [
    "SigninLogs", 60,
    "AuditLogs", 120,
    "AzureActivity", 120,
    "AWSCloudTrail", 60,
    "DeviceProcessEvents", 30,
    "OfficeActivity", 180
];
union withsource=TableName isfuzzy=true SigninLogs, AuditLogs, AzureActivity, AWSCloudTrail, DeviceProcessEvents, OfficeActivity
| where TimeGenerated > ago(1d)
| summarize LastSeen = max(TimeGenerated) by TableName
| join kind=rightouter expected on TableName
| extend TableName = coalesce(TableName, TableName1)
| extend MinutesSilent = iff(isnull(LastSeen), 1440, datetime_diff('minute', now(), LastSeen))
| where MinutesSilent > MaxSilenceMinutes
| project TableName, LastSeen, MinutesSilent, MaxSilenceMinutes
```

> The `rightouter` join keeps tables that returned no rows at all, which is the case you most need to catch. The intervals are suggested defaults, tune to your environment: set each interval from the source's real quiet periods (weekends, nights), not a guess.

## Preconditions

- Read access to the SIEM and to the source platform (cloud account, tenant, endpoint console).
- The log source onboarding record for this source (collection path, owners).
- Contact for the collection owner team.

## Steps

1. **Confirm it is really silent, not delayed.** Check ingestion delay and the source's own clock:
   ```kql
   <TableName>
   | where TimeGenerated > ago(6h)
   | summarize Rows = count(), LastEvent = max(TimeGenerated), LastIngest = max(ingestion_time())
   ```
   If LastIngest is recent but LastEvent is old, events are arriving late or with bad timestamps: go to step 6.
2. **Check partial silence.** A source can be "up" while one account, subscription, or host group is missing:
   ```kql
   AWSCloudTrail
   | where TimeGenerated > ago(2d)
   | summarize LastSeen = max(TimeGenerated) by RecipientAccountId
   | where LastSeen < ago(2h)
   ```
   ```kql
   // Endpoint sensors that stopped reporting (Defender XDR advanced hunting)
   DeviceInfo
   | where Timestamp > ago(7d)
   | summarize LastSeen = max(Timestamp) by DeviceName, OSPlatform
   | where LastSeen < ago(1d)
   ```
   ```kql
   // Azure Monitor Agent / Log Analytics agents
   Heartbeat
   | where TimeGenerated > ago(2d)
   | summarize LastHeartbeat = max(TimeGenerated) by Computer, Category
   | where LastHeartbeat < ago(1h)
   ```
3. **Check the SIEM side.**
   ```kql
   SentinelHealth
   | where TimeGenerated > ago(2d) and SentinelResourceType == "Data connector"
   | where Status != "Success"
   | project TimeGenerated, SentinelResourceName, Status, Description
   ```
   Also check workspace ingestion problems, including the daily cap (a hit cap stops ingestion for all tables):
   ```kql
   _LogOperation
   | where TimeGenerated > ago(2d) and Category =~ "Ingestion"
   | project TimeGenerated, Operation, Level, Detail
   ```
4. **Check the source side.** Work along the collection path in the onboarding record, from origin to SIEM.

   AWS CloudTrail:
   ```bash
   aws cloudtrail describe-trails
   aws cloudtrail get-trail-status --name <trail-name>        # IsLogging, LatestDeliveryTime, LatestDeliveryError
   aws s3 ls s3://<log-bucket>/AWSLogs/<org-id>/<account-id>/CloudTrail/<region>/2026/12/07/
   aws sqs get-queue-attributes --queue-url <queue-url> --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible
   ```
   Growing queue depth means the SIEM consumer is failing. Empty bucket prefix means CloudTrail delivery or the bucket policy broke.

   Azure activity and resource logs:
   ```bash
   az monitor diagnostic-settings subscription list --subscription <subscription-id>
   az monitor diagnostic-settings list --resource <resource-id>
   ```

   Entra ID sign-in and audit logs:
   ```bash
   az rest --method get --url "https://management.azure.com/providers/microsoft.aadiam/diagnosticSettings?api-version=2017-04-01"
   ```
   Confirm the setting still exists, still targets the right workspace, and still has the log categories enabled.
5. **Treat deletion as a possible attack.** If a trail was stopped, a diagnostic setting was deleted, or an agent was uninstalled, find who did it before fixing:
   ```kql
   AzureActivity
   | where TimeGenerated > ago(7d)
   | where OperationNameValue =~ "MICROSOFT.INSIGHTS/DIAGNOSTICSETTINGS/DELETE"
   | project TimeGenerated, Caller, CallerIpAddress, _ResourceId
   ```
   ```bash
   aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=StopLogging --max-results 20
   ```
   If the actor is not a known change (no change ticket, unknown principal), stop and escalate to the SOC as a defence evasion incident (T1562.008 for cloud logs, T1562.001 for agents). Do not restore until IR agrees, because restoring may destroy their evidence of the change.
6. **Restore.** Fix through infrastructure as code where the config lives (onboarding record section 3), then apply. Common fixes:
   - Expired credential or secret on a connector: rotate and update the connector.
   - Bucket policy or KMS key policy changed: restore from the IaC baseline.
   - Workspace cap hit: raise cap or filter at source, and record the cost decision.
   - Agent removed or broken: redeploy via the endpoint or VM management tool.
   - Schema or API change by the vendor: update the parser, rerun the source validation tests.
7. **Backfill if possible.** Many sources can be re-read from where they landed:
   - CloudTrail: files remain in S3; investigate gaps with Athena or CloudTrail Lake even if the SIEM copy cannot be replayed.
   - Entra ID: sign-in and audit logs are kept in the portal and Graph for a limited number of days (depends on licence), export the gap window if needed for an open investigation.
   - Endpoint: sensors usually buffer locally and send when reconnected; confirm events with timestamps inside the gap arrive.
8. **Measure the blind window.** Record start (last good event) and end (first event after restore). List every rule that depends on the source (onboarding record section 7). For a tier 1 source and a window over 4 hours, run the key hunts for that window from the backfilled data or the source's own console.
9. **Prevent repeat.** Add or fix the health check that should have caught this earlier. If the cause was an unreviewed change, ask for a policy guardrail (for example, an SCP denying `cloudtrail:StopLogging` and `cloudtrail:DeleteTrail` outside the log admin role, or an Azure Policy that deploys diagnostic settings if missing).

## Verification

- Silent-source query returns nothing for this table, and partial-silence queries show all accounts, subscriptions, or hosts present.
- A fresh test event (for example `aws sts get-caller-identity` from a test role, or a test sign-in) appears in the SIEM within the expected latency.
- Dependent rules ran successfully in their next scheduled run (SentinelHealth shows Success).

## Rollback

- If the restore change breaks something else (wrong workspace, duplicate ingestion, cost spike), revert the IaC change and reapply the previous known-good version, then retry with a narrower fix.

## Evidence to keep

- Start and end of the blind window, per scope (account, subscription, host group).
- Root cause and who or what made the change, with the audit log entries.
- List of dependent rules and results of any gap-window hunts.
- The IaC change that restored collection and the health check added.

## Escalate when

- The silence was caused by an unauthorised or unexplained change to logging: SOC and incident response immediately (../../incident-responder/).
- Tier 1 source silent for more than 1 hour with no cause found: notify the SOC shift lead so analysts know the gap, and the collection owner's on-call.
- Blind window overlaps an open incident: tell the incident lead, whose timeline must show the gap.
