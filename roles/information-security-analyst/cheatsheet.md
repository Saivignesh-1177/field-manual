# Information Security Analyst: cheatsheet

The commands, queries and decisions used most in a Microsoft 365 / Entra / Intune / Defender shop, with notes for other stacks.

Use when: you are in the middle of triage and need the exact line, not the explanation.

> Modules: `Install-Module Microsoft.Graph -Scope CurrentUser`, `Install-Module ExchangeOnlineManagement -Scope CurrentUser`. Read-only first, change second. Lines marked ⚠️ change state.

---

## Connect

```powershell
# Graph with only the scopes you need for triage (read)
Connect-MgGraph -Scopes "AuditLog.Read.All","User.Read.All","IdentityRiskyUser.Read.All","DeviceManagementManagedDevices.Read.All"
# Exchange Online (mail trace, transport)
Connect-ExchangeOnline
# Security & Compliance PowerShell (content search and purge)
Connect-IPPSSession
# Who am I connected as, and with which scopes (why: avoid acting in the wrong tenant)
Get-MgContext | Select-Object Account, TenantId, Scopes
```

## Phishing: inspect

```powershell
# Find all deliveries of a reported message by sender and subject in the last 48 h (why: size the campaign)
# Get-MessageTraceV2: last 90 days searchable, max 10 days per query, 1000 rows by default (-ResultSize up to 5000)
Get-MessageTraceV2 -SenderAddress "<sender>@contoso.example" -StartDate (Get-Date).AddHours(-48) -EndDate (Get-Date) |
  Where-Object Subject -like "*<subject-fragment>*" | Select-Object Received, RecipientAddress, Subject, Status
```

```kql
// Defender XDR advanced hunting: every recipient of a campaign by network message ID or sender (why: scope before purge)
EmailEvents
| where Timestamp > ago(2d)
| where SenderFromAddress == "<sender>@contoso.example" or NetworkMessageId == "<network-message-id>"
| project Timestamp, RecipientEmailAddress, Subject, DeliveryAction, DeliveryLocation, ThreatTypes, NetworkMessageId

// Who clicked a URL from the campaign (why: clickers move to the suspicious login runbook)
UrlClickEvents
| where Timestamp > ago(2d)
| where Url has "<malicious-domain>"
| project Timestamp, AccountUpn, Url, ActionType, IsClickedThrough

// URLs in a message (why: get every link, not just the visible one)
EmailUrlInfo
| where NetworkMessageId == "<network-message-id>"
| project Url, UrlDomain
```

| Header field | What to look for | Why |
|---|---|---|
| `Authentication-Results` | `spf=`, `dkim=`, `dmarc=` pass or fail | Fail on a domain that normally passes = spoof |
| `Return-Path` vs `From` | Different organisational domains | Common in phishing, also normal for some mailing services |
| `Reply-To` | Free-mail or lookalike domain | Classic payment-fraud pattern |
| `Received` (bottom-most) | Originating IP and host | Feed to reputation lookup |
| `X-MS-Exchange-Organization-SCL` | 5 or higher | Already rated spam by filter |

```bash
# DMARC and SPF policy of the claimed sender (why: p=none means spoofing is not blocked)
dig +short TXT _dmarc.<domain>
dig +short TXT <domain>
# Hash an attachment saved to an isolated analysis host (why: look up without opening)
sha256sum <file>
```
```powershell
Get-FileHash -Algorithm SHA256 <file>
```

## Phishing: contain

```powershell
# 1. Dry run: content search scoped to the campaign, check the count first
New-ComplianceSearch -Name "phish-<ticket-id>" -ExchangeLocation All -ContentMatchQuery '(From:<sender>@contoso.example) AND (Subject:"<subject>") AND (Received>=<yyyy-mm-dd>)'
Start-ComplianceSearch -Identity "phish-<ticket-id>"
Get-ComplianceSearch -Identity "phish-<ticket-id>" | Select-Object Status, Items
# 2. ⚠️ Purge to Recoverable Items (soft delete, recoverable by admin)
New-ComplianceSearchAction -SearchName "phish-<ticket-id>" -Purge -PurgeType SoftDelete
# 3. ⚠️ Block sender and URL in Tenant Allow/Block List (why: stop the next wave; 30-day expiry is a suggested default)
# Preview existing entries first: Get-TenantAllowBlockListItems -ListType Sender
New-TenantAllowBlockListItems -ListType Sender -Block -Entries "<sender>@contoso.example" -ExpirationDate (Get-Date).AddDays(30)
New-TenantAllowBlockListItems -ListType Url -Block -Entries "<malicious-domain>/*" -ExpirationDate (Get-Date).AddDays(30)
```
> Prefer the Defender portal "Take action" on the email entity when available: it logs the action against the message and keeps an action history.

## Suspicious sign-in

```powershell
# Last 50 sign-ins for a user (why: location, app, client, result)
Get-MgAuditLogSignIn -Filter "userPrincipalName eq '<user@contoso.example>'" -Top 50 |
  Select-Object CreatedDateTime, AppDisplayName, IpAddress, ClientAppUsed, ConditionalAccessStatus, @{n='Country';e={$_.Location.CountryOrRegion}}, @{n='Error';e={$_.Status.ErrorCode}}
# Risky users and risk level
Get-MgRiskyUser -Filter "riskLevel eq 'high'" | Select-Object UserPrincipalName, RiskLevel, RiskState, RiskLastUpdatedDateTime
# Registered MFA methods (why: attacker-added method is a strong compromise signal)
Get-MgUserAuthenticationMethod -UserId <user@contoso.example>
```
```powershell
# Needs write scopes: Connect-MgGraph -Scopes "User.ReadWrite.All","IdentityRiskyUser.ReadWrite.All"
# ⚠️ Kill sessions and refresh tokens
Revoke-MgUserSignInSession -UserId <user@contoso.example>
# ⚠️ Disable account
Update-MgUser -UserId <user@contoso.example> -AccountEnabled:$false
# ⚠️ Mark confirmed compromised (feeds risk engine) or dismiss after a false positive
Confirm-MgRiskyUserCompromised -UserIds <user-object-id>
Invoke-MgDismissRiskyUser -UserIds <user-object-id>
```

```kql
// Sentinel: successful sign-ins from more than one country in 24 h (why: impossible travel sanity check)
SigninLogs
| where TimeGenerated > ago(1d) and ResultType == "0"
| summarize Countries = make_set(LocationDetails.countryOrRegion), IPs = make_set(IPAddress) by UserPrincipalName
| where array_length(Countries) > 1

// New inbox rules after a suspicious sign-in (why: forwarding and delete rules are the usual persistence)
OfficeActivity
| where TimeGenerated > ago(7d)
| where Operation in ("New-InboxRule","Set-InboxRule","UpdateInboxRules","Set-Mailbox")
| where UserId =~ "<user@contoso.example>"
| project TimeGenerated, Operation, Parameters, ClientIP
```
```powershell
# Inbox rules and forwarding for one mailbox
Get-InboxRule -Mailbox <user@contoso.example> | Select-Object Name, Enabled, ForwardTo, RedirectTo, DeleteMessage, MoveToFolder
Get-Mailbox <user@contoso.example> | Select-Object ForwardingSmtpAddress, DeliverToMailboxAndForward
```

## Devices

```powershell
# Devices for a user (why: find the lost one, check compliance and last check-in)
Get-MgDeviceManagementManagedDevice -Filter "userPrincipalName eq '<user@contoso.example>'" |
  Select-Object Id, DeviceName, OperatingSystem, SerialNumber, IsEncrypted, ComplianceState, LastSyncDateTime
# BitLocker recovery key IDs for an Entra device ID (why: prove the disk was encrypted)
Get-MgInformationProtectionBitlockerRecoveryKey -Filter "deviceId eq '<entra-device-id>'"
# Needs DeviceManagementManagedDevices.PrivilegedOperations.All. Preview: confirm the target with Get-MgDeviceManagementManagedDevice -ManagedDeviceId <managed-device-id>
# ⚠️ Remote lock
Lock-MgDeviceManagementManagedDeviceRemote -ManagedDeviceId <managed-device-id>
# ⚠️⚠️ Full wipe (irreversible). Check legal hold first.
Clear-MgDeviceManagementManagedDevice -ManagedDeviceId <managed-device-id>
```

## Hygiene checks (weekly)

The 30-day and 7-day staleness thresholds below are suggested defaults, tune to your environment.

```powershell
# Users with no MFA method registered (why: weekly MFA gap list; cross-check AccountEnabled with Get-MgUser)
Get-MgReportAuthenticationMethodUserRegistrationDetail -All |
  Where-Object { -not $_.IsMfaRegistered } | Select-Object UserPrincipalName, IsAdmin
# Devices that have not checked in for 30 days (why: stale or lost devices)
Get-MgDeviceManagementManagedDevice -All | Where-Object LastSyncDateTime -lt (Get-Date).AddDays(-30) |
  Select-Object DeviceName, UserPrincipalName, LastSyncDateTime
# Laptops not encrypted
Get-MgDeviceManagementManagedDevice -All | Where-Object { $_.OperatingSystem -in 'Windows','macOS' -and -not $_.IsEncrypted } |
  Select-Object DeviceName, UserPrincipalName, OperatingSystem
```

```kql
// Defender: devices in inventory with no recent sensor data (why: EDR coverage gap)
DeviceInfo
| summarize LastSeen = max(Timestamp) by DeviceName, DeviceId, OSPlatform
| where LastSeen < ago(7d)
```

## Decisions

Timings in this table (for example the 24 h wipe wait) are suggested defaults, tune to your environment.

| Situation | Decision | Go to |
|---|---|---|
| User reported, no click, no reply | Purge campaign, block, close | [phishing-report](runbooks/phishing-report.md) |
| User entered credentials | Revoke sessions, reset password, check MFA methods, escalate | [suspicious-login](runbooks/suspicious-login.md) |
| User ran an attachment or macro | Isolate device in EDR, escalate to incident response | [shared/incident-postmortem](../../shared/incident-postmortem.md) after |
| Payment change request by mail | Hold payment, verify by known phone number, never by reply | [phishing-report](runbooks/phishing-report.md) step 9 |
| Laptop lost, encrypted, checked in recently | Lock, revoke sessions, wipe after 24 h or on confirmed theft | [lost-device](runbooks/lost-device.md) |
| Laptop lost, encryption unknown | Treat as data exposure, escalate to privacy and GRC | [lost-device](runbooks/lost-device.md) |
| Involuntary leaver | Disable at the time of meeting, not after | [user-offboarding](runbooks/user-offboarding.md) |
| Admin account involved in anything | Escalate immediately, no solo containment | Incident Responder on call |

## Other stacks

| Task | Google Workspace | Okta | CrowdStrike / SentinelOne |
|---|---|---|---|
| Find campaign | Admin console: Security, Investigation tool, Gmail log events | n/a | n/a |
| Kill sessions | Admin console: user, Sign-in cookies reset | `curl -X DELETE -H "Authorization: SSWS <token>" https://<org>.okta.com/api/v1/users/<user-id>/sessions` ⚠️ | n/a |
| Isolate host | n/a | n/a | Console "Network contain" / "Disconnect from network" |
