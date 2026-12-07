---
title: Incident Responder Cheatsheet
role: incident-responder
type: cheatsheet
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Incident Responder Cheatsheet

The scoping, preservation and containment commands an incident responder reaches for most, on one page.

Use when: you are on an active incident and need the exact command now. Full procedures live in [runbooks/](runbooks/).

Order of operations on every incident: **confirm who you are, preserve, scope, contain, eradicate, recover.** Destructive steps carry ⚠️.

## 0. First five minutes

| Check | Why |
|---|---|
| Name the incident commander and scribe in the channel topic | One voice on the bridge |
| Move comms out of band if identity or email is compromised | Attacker may read the incident chat |
| Start the [timeline](templates/incident-timeline.md) with UTC times | Memory fails within hours |
| Open the [chain of custody](templates/evidence-chain-of-custody.md) log | Evidence admissibility and audit |
| Set severity from the matrix in the [plan](templates/incident-response-plan.md) | Drives cadence and who gets paged |

## 1. Confirm your own context

```bash
aws sts get-caller-identity                      # which account and principal your CLI is acting as
az account show --output table                   # which tenant and subscription az is pointed at
kubectl config current-context                   # which cluster kubectl will hit
```

```powershell
Get-MgContext | Select-Object Account, TenantId, Scopes   # Graph session identity and scopes
```

## 2. Preserve evidence (before containment)

```bash
# AWS: snapshot every EBS volume on the instance
aws ec2 describe-instances --instance-ids <instance-id> \
  --query "Reservations[].Instances[].BlockDeviceMappings[].Ebs.VolumeId" --output text
aws ec2 create-snapshot --volume-id <volume-id> --description "IR-<case-id> <instance-id>"   # disk image for forensics
aws ec2 modify-instance-attribute --instance-id <instance-id> --disable-api-termination        # stop someone terminating the evidence

# Azure: snapshot the OS disk of a VM
az vm show --resource-group <rg> --name <vm> --query "storageProfile.osDisk.managedDisk.id" --output tsv
az snapshot create --resource-group <rg> --name ir-<case-id>-osdisk --source <disk-id>            # disk image for forensics

# Kubernetes: capture pod state before touching it
kubectl get pod <pod> -n <ns> -o yaml > ir-<case-id>-pod.yaml           # spec, image digest, service account, node
kubectl logs <pod> -n <ns> --all-containers --timestamps > ir-<case-id>-logs.txt
kubectl logs <pod> -n <ns> --previous --timestamps > ir-<case-id>-logs-prev.txt   # logs from the last crashed container
kubectl get events -n <ns> --sort-by=.lastTimestamp > ir-<case-id>-events.txt
```

```bash
sha256sum ir-<case-id>-* > ir-<case-id>.sha256          # hash every artifact, record in chain of custody
```

## 3. Scope: AWS

```bash
# CloudTrail event history: management events, last 90 days, one lookup attribute per call
aws cloudtrail lookup-events --lookup-attributes AttributeKey=AccessKeyId,AttributeValue=<access-key-id> \
  --start-time <yyyy-mm-ddThh:mm:ssZ> --max-results 50                                  # what a key did
aws cloudtrail lookup-events --lookup-attributes AttributeKey=Username,AttributeValue=<user-name> --max-results 50
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=CreateAccessKey --max-results 50   # persistence

aws iam get-access-key-last-used --access-key-id <access-key-id>      # last service and region used
aws iam list-access-keys --user-name <user-name>                      # all keys on the user
aws iam list-attached-user-policies --user-name <user-name>           # includes AWS quarantine policy if auto-applied
aws iam list-user-policies --user-name <user-name>                    # inline policies the attacker may have added
aws guardduty list-detectors
aws guardduty list-findings --detector-id <detector-id>
```

Persistence event names worth a lookup each: `CreateUser`, `CreateAccessKey`, `CreateLoginProfile`, `UpdateLoginProfile`, `AttachUserPolicy`, `PutUserPolicy`, `CreateRole`, `UpdateAssumeRolePolicy`, `CreateFunction20150331`, `RunInstances`, `ImportKeyPair`, `StopLogging`, `DeleteTrail`.

## 4. Scope: Entra ID, Azure, Microsoft 365 (KQL)

Sentinel uses `TimeGenerated`; Defender XDR advanced hunting uses `Timestamp` for Device* and Email* tables.

```kusto
// Sign-ins for a user: where from, what app, did CA apply
SigninLogs
| where TimeGenerated > ago(14d) and UserPrincipalName =~ "<upn>"
| project TimeGenerated, IPAddress, Location, AppDisplayName, ResultType, ConditionalAccessStatus, UserAgent, CorrelationId
| order by TimeGenerated asc
```

```kusto
// Persistence in the directory: new MFA methods, app creds, role adds, consents
AuditLogs
| where TimeGenerated > ago(14d)
| where OperationName has_any ("security info", "Add service principal credentials", "Add member to role", "Consent to application", "Add owner to application")
| project TimeGenerated, OperationName, InitiatedBy, TargetResources, Result
```

```kusto
// Azure control plane actions by the identity
AzureActivity
| where TimeGenerated > ago(14d) and Caller =~ "<upn-or-object-id>"
| project TimeGenerated, OperationNameValue, ActivityStatusValue, ResourceGroup, _ResourceId, CallerIpAddress
```

```kusto
// Mailbox rules and forwarding changes
OfficeActivity
| where TimeGenerated > ago(30d)
| where Operation in ("New-InboxRule", "Set-InboxRule", "UpdateInboxRules", "Set-Mailbox")
| project TimeGenerated, UserId, Operation, ClientIP, Parameters
```

```kusto
// Ransomware precursors on endpoints (T1490)
DeviceProcessEvents
| where Timestamp > ago(7d)
| where FileName in~ ("vssadmin.exe", "wbadmin.exe", "bcdedit.exe", "wmic.exe")
| where ProcessCommandLine has_any ("delete shadows", "shadowcopy delete", "delete catalog", "recoveryenabled no")
| project Timestamp, DeviceName, AccountName, ProcessCommandLine, InitiatingProcessFileName
```

```kusto
// Mass rename burst per device (T1486)
DeviceFileEvents
| where Timestamp > ago(1d) and ActionType == "FileRenamed"
| summarize Renames = count() by DeviceName, bin(Timestamp, 5m)
| where Renames > 500   // suggested default, tune to your environment
```

```bash
az role assignment list --assignee <upn-or-object-id> --all --output table      # what the identity can touch
az monitor activity-log list --caller <upn> --start-time <yyyy-mm-ddThh:mm:ssZ> --output table
az ad sp credential list --id <app-id> --output table                            # secrets and certs on a service principal
```

## 5. Contain: identity

```bash
# AWS user (read first: list-access-keys and list-attached-user-policies above)
# ⚠️ deactivates the key; reversible with --status Active
aws iam update-access-key --user-name <user-name> --access-key-id <access-key-id> --status Inactive
# ⚠️ blocks every action for the user; reversible with detach-user-policy
aws iam attach-user-policy --user-name <user-name> --policy-arn arn:aws:iam::aws:policy/AWSDenyAll

# AWS role: invalidate sessions issued before now (same policy the console "Revoke active sessions" writes)
aws iam list-role-policies --role-name <role-name>                       # preview: existing inline policies
# ⚠️ every session issued before the time in revoke.json loses access, including legitimate workloads
aws iam put-role-policy --role-name <role-name> --policy-name AWSRevokeOlderSessions --policy-document file://revoke.json
```

`revoke.json` (set the time to now, UTC):

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Deny",
    "Action": "*",
    "Resource": "*",
    "Condition": { "DateLessThan": { "aws:TokenIssueTime": "<yyyy-mm-ddThh:mm:ssZ>" } }
  }]
}
```

```powershell
# Entra ID user
Connect-MgGraph -Scopes "User.ReadWrite.All","User.RevokeSessions.All","UserAuthenticationMethod.Read.All"
Get-MgUser -UserId <upn> -Property AccountEnabled | Format-List   # preview: record prior state
# ⚠️ disables the account and kills its sessions
Update-MgUser -UserId <upn> -AccountEnabled:$false            # block new sign-ins
Revoke-MgUserSignInSession -UserId <upn>                      # invalidate refresh tokens and session cookies
Get-MgUserAuthenticationMethod -UserId <upn>                  # look for methods the attacker registered
```

```bash
az ad user show --id <upn> --query accountEnabled           # preview: record prior state
az ad user update --id <upn> --account-enabled false          # ⚠️ same block via az CLI
```

## 6. Contain: workload and network

```bash
# AWS: swap the instance onto an isolation security group with no rules (read current groups first)
aws ec2 describe-instances --instance-ids <instance-id> --query "Reservations[].Instances[].SecurityGroups"
aws ec2 modify-instance-attribute --instance-id <instance-id> --groups <isolation-sg-id> --dry-run   # checks permissions only
# ⚠️ replaces all security groups on the primary ENI; existing tracked connections may persist until they close
aws ec2 modify-instance-attribute --instance-id <instance-id> --groups <isolation-sg-id>
```

```bash
# Kubernetes: quarantine label plus deny-all policy, keep pod alive for forensics
kubectl label pod <pod> -n <ns> ir-quarantine=true --overwrite
kubectl apply -f quarantine-netpol.yaml --dry-run=server   # preview
kubectl apply -f quarantine-netpol.yaml          # ⚠️ cuts pod traffic; see runbooks/compromised-kubernetes-workload.md
kubectl cordon <node> --dry-run=server           # preview
kubectl cordon <node>                            # ⚠️ no new pods on the affected node
```

Endpoint isolation: Defender XDR device page, action **Isolate device** (keeps the Defender channel open, cuts everything else). Do not power off a ransomware host before memory capture if you can avoid it.

## 7. Email (Exchange Online PowerShell)

```powershell
Connect-ExchangeOnline
Get-InboxRule -Mailbox <upn> | Select-Object Name, Enabled, From, SubjectContainsWords, MoveToFolder, ForwardTo, RedirectTo, DeleteMessage
Get-Mailbox -Identity <upn> | Select-Object ForwardingSmtpAddress, ForwardingAddress, DeliverToMailboxAndForward
Disable-InboxRule -Mailbox <upn> -Identity "<rule-name>" -WhatIf                 # preview
Disable-InboxRule -Mailbox <upn> -Identity "<rule-name>"                         # ⚠️ reversible, keeps the rule as evidence
Set-Mailbox -Identity <upn> -ForwardingSmtpAddress $null -ForwardingAddress $null -DeliverToMailboxAndForward $false -WhatIf   # preview
Set-Mailbox -Identity <upn> -ForwardingSmtpAddress $null -ForwardingAddress $null -DeliverToMailboxAndForward $false           # ⚠️ removes forwarding; record the Get-Mailbox output first
Get-MessageTraceV2 -SenderAddress <upn> -StartDate (Get-Date).AddDays(-7) -EndDate (Get-Date)   # what left the mailbox; max 10 days per query, 90 days back
```

## 8. Leaked secret in a repo

```bash
gh api "repos/<owner>/<repo>/secret-scanning/alerts?state=open"                     # open secret scanning alerts
gh api repos/<owner>/<repo>/secret-scanning/alerts/<alert-number>/locations         # commit, path, line
```

Rotate first, then clean history. History rewrite never un-leaks a secret.

## 9. Decisions

| Situation | Default call | Why |
|---|---|---|
| Disable user vs revoke sessions | Both, revoke right after disable | Disable stops new sign-ins; existing tokens keep working until revoked |
| Delete vs deactivate an access key | Deactivate | Reversible and keeps the key ID for CloudTrail correlation |
| Terminate vs isolate an instance | Isolate and snapshot | Termination destroys volatile and disk evidence |
| Delete vs quarantine a pod | Quarantine | Deleting loses the filesystem layer and process state |
| Wipe vs rebuild a ransomware host | Rebuild from known-good image | You cannot prove a cleaned host is clean |
| Notify customers or regulator | Not IR's call | Fill the [decision record](templates/notification-decision-record.md), counsel decides |
