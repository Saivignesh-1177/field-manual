---
title: SOC Analyst Cheatsheet
role: soc-analyst
type: cheatsheet
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# SOC Analyst Cheatsheet

The queries, commands and decisions a SOC analyst runs most, on one page.

Use when: you are mid-triage and need the query, not the explanation.

Notes: Sentinel tables use `TimeGenerated`. Defender XDR advanced hunting tables (Device*, Alert*, CloudAppEvents, EmailEvents, IdentityLogonEvents) use `Timestamp`; when those tables are streamed into Sentinel, `TimeGenerated` also works. `AADNonInteractiveUserSignInLogs` stores `LocationDetails` and `DeviceDetail` as strings, so convert them with `parse_json()` before a union with `SigninLogs` (otherwise the union splits them into `_string` and `_dynamic` columns). Thresholds in queries and decision tables are suggested defaults, tune to your environment.

## 1. Entra ID sign-in result codes worth memorising

| ResultType | Meaning | Analyst read |
|---|---|---|
| 0 | Success | Check what came after |
| 50126 | Bad username or password | Spray or stuffing if many users per IP |
| 50053 | Account locked (smart lockout) or IP blocked | Brute force pressure |
| 50074 / 50076 | Strong auth required | Password was correct. Treat as credential compromise signal |
| 500121 | Strong auth failed (includes MFA denied by user) | MFA fatigue signal when repeated |
| 53003 | Blocked by Conditional Access | Policy worked; check if the password was correct |
| 50158 | External security challenge not satisfied | Third-party MFA or CA control |

## 2. Identity (KQL)

All sign-ins for one user, interactive and non-interactive, with location. Why: the base of every identity triage.
```kql
union SigninLogs,
      (AADNonInteractiveUserSignInLogs | extend LocationDetails = parse_json(LocationDetails), DeviceDetail = parse_json(DeviceDetail))
| where TimeGenerated > ago(7d)
| where UserPrincipalName =~ "<upn>"
| extend Loc = LocationDetails, Dev = DeviceDetail
| project TimeGenerated, Type, IPAddress, Country = tostring(Loc.countryOrRegion), City = tostring(Loc.city),
          AppDisplayName, ClientAppUsed, ResultType, ResultDescription, ConditionalAccessStatus,
          RiskLevelDuringSignIn, DeviceId = tostring(Dev.deviceId), TrustType = tostring(Dev.trustType), UserAgent, CorrelationId
| sort by TimeGenerated asc
```

Who else used this IP. Why: one IP across many accounts means a campaign, not a traveller.
```kql
SigninLogs
| where TimeGenerated > ago(14d)
| where IPAddress == "<ip>"
| summarize Attempts = count(), Successes = countif(ResultType == "0"), Users = make_set(UserPrincipalName, 50) by ResultType
```

Password spray shape. Why: many users, few attempts each, one or a few IPs.
```kql
SigninLogs
| where TimeGenerated > ago(1d)
| where ResultType in ("50126", "50053")
| summarize Users = dcount(UserPrincipalName), Attempts = count() by IPAddress
| where Users > 10
| sort by Users desc
```

Repeated MFA denials. Why: MFA fatigue (T1621).
```kql
SigninLogs
| where TimeGenerated > ago(1d)
| where ResultType == "500121"
| summarize Denials = count(), IPs = make_set(IPAddress, 20), Details = make_set(tostring(Status.additionalDetails), 10) by UserPrincipalName
| where Denials >= 3
```

Directory changes made by or to a user. Why: what did the attacker do after sign-in (T1098).
```kql
AuditLogs
| where TimeGenerated > ago(7d)
| where tostring(InitiatedBy.user.userPrincipalName) =~ "<upn>"
     or tostring(TargetResources) has "<upn>"
| project TimeGenerated, OperationName, Result, Initiator = tostring(InitiatedBy.user.userPrincipalName),
          InitiatorApp = tostring(InitiatedBy.app.displayName), Targets = TargetResources
| sort by TimeGenerated asc
```

New MFA method registered. Why: attackers add their own authenticator for persistence.
```kql
AuditLogs
| where TimeGenerated > ago(7d)
| where OperationName has "security info" or OperationName has "Update user"
| where tostring(TargetResources) has "<upn>"
| project TimeGenerated, OperationName, Result, InitiatedBy, TargetResources
```

## 3. Identity (Graph PowerShell)

```powershell
Connect-MgGraph -Scopes "User.ReadWrite.All","UserAuthenticationMethod.ReadWrite.All","Directory.Read.All"
Get-MgUser -UserId <upn> -Property AccountEnabled,LastPasswordChangeDateTime | Format-List   # state before you act
Get-MgUserAuthenticationMethod -UserId <upn>                                                 # look for methods the user did not add
Revoke-MgUserSignInSession -UserId <upn>                                                     # invalidates refresh tokens and session cookies
Update-MgUser -UserId <upn> -AccountEnabled:$false                                           # ⚠️ disable; record prior state first
```
Revoking sessions does not kill access tokens already issued (they live up to their lifetime, often 60 to 90 minutes) unless Continuous Access Evaluation applies to that app. Disable the account if the attacker is active.

## 4. Endpoint (Defender XDR advanced hunting)

Alert and its evidence. Why: get the file, device, user and IP behind an alert id.
```kql
AlertInfo
| where AlertId == "<alert-id>"
| join kind=inner AlertEvidence on AlertId
| project Timestamp, Title, Severity, Category, AttackTechniques, EntityType, EvidenceRole, DeviceName, AccountName, FileName, SHA256, RemoteIP
```

Process tree around the alert time. Why: find the parent that matters.
```kql
DeviceProcessEvents
| where DeviceName =~ "<device>"
| where Timestamp between (datetime(<start>) .. datetime(<end>))
| project Timestamp, AccountName, InitiatingProcessFileName, InitiatingProcessCommandLine, FileName, ProcessCommandLine, SHA256
| sort by Timestamp asc
```

Where else has this hash been seen. Why: scope in one query.
```kql
DeviceFileEvents
| where Timestamp > ago(30d)
| where SHA256 == "<sha256>"
| summarize FirstSeen = min(Timestamp), LastSeen = max(Timestamp), Paths = make_set(FolderPath, 10) by DeviceName
```

Network calls from the malicious process. Why: C2 and exfil destinations to block.
```kql
DeviceNetworkEvents
| where Timestamp > ago(7d)
| where InitiatingProcessSHA256 == "<sha256>"
| summarize Connections = count() by RemoteIP, RemoteUrl, RemotePort, DeviceName
```

## 5. Data and SaaS

Files downloaded by a user, per hour. Why: mass download triage (T1530).
```kql
OfficeActivity
| where TimeGenerated > ago(2d)
| where UserId =~ "<upn>"
| where Operation in ("FileDownloaded", "FileSyncDownloadedFull")
| summarize Files = count(), Sites = dcount(Site_Url) by bin(TimeGenerated, 1h), ClientIP
```

Sharing links created. Why: anonymous links are a quiet exfil path.
```kql
OfficeActivity
| where TimeGenerated > ago(7d)
| where Operation in ("AnonymousLinkCreated", "SharingInvitationCreated", "CompanyLinkCreated")
| where UserId =~ "<upn>"
| project TimeGenerated, Operation, SourceFileName, Site_Url, ClientIP
```

## 6. Cloud control plane

Azure role assignments created. Why: privilege escalation (T1098.003).
```kql
AzureActivity
| where TimeGenerated > ago(7d)
| where OperationNameValue =~ "MICROSOFT.AUTHORIZATION/ROLEASSIGNMENTS/WRITE"
| where ActivityStatusValue in~ ("Success", "Succeeded")
| project TimeGenerated, Caller, CallerIpAddress, _ResourceId, Properties
```

```bash
az role assignment list --assignee <upn-or-object-id> --all -o table      # what the principal holds now
aws cloudtrail lookup-events --lookup-attributes AttributeKey=Username,AttributeValue=<iam-user> --max-results 50 --output json
aws cloudtrail lookup-events --lookup-attributes AttributeKey=EventName,AttributeValue=CreateAccessKey --max-results 50
aws iam list-access-keys --user-name <iam-user>
aws iam list-attached-user-policies --user-name <iam-user>
```
`lookup-events` covers management events for the last 90 days in one region. S3 object reads (data events) need a trail or CloudTrail Lake.

## 7. Decisions

| Question | If yes | If no |
|---|---|---|
| Did the attacker get a token (ResultType 0 from the bad IP)? | Treat as compromise: revoke, reset, escalate | Treat as attempt: block IP if campaign, confirm MFA state |
| Is the device managed and compliant? | Lower suspicion, still check user agent and IP | Raise suspicion |
| Same IP hit more than 5 users? | Campaign: escalate to IR, block IP at CA | Single-user triage |
| Privileged account involved (Global Admin, Owner, root, AdministratorAccess)? | Escalate immediately, regardless of verdict confidence | Normal SLA |
| Containment action outside the pre-approved list? | Call the on-call incident responder | Act, then record |

ATT&CK quick map: T1078.004 valid cloud accounts, T1110.003 password spraying, T1621 MFA request generation, T1528 steal application access token, T1098.001 additional cloud credentials, T1098.003 additional cloud roles, T1530 data from cloud storage, T1567 exfiltration over web service, T1204.002 malicious file, T1566 phishing.
