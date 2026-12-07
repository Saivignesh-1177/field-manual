---
title: MFA Fatigue (Push Bombing)
role: soc-analyst
type: runbook
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# MFA Fatigue (Push Bombing)

Handle a burst of MFA prompts against a user, which means the attacker already has the password.

Use when: repeated MFA denials (ResultType 500121), a user reports unexpected prompts, or a "user reported suspicious activity" risk event fires. ATT&CK: T1621, with T1078.004 if a prompt was approved.

## Trigger

- Analytics rule on repeated 500121 results, or
- Entra ID Protection risk detection `userReportedSuspiciousActivity`, or
- Service desk ticket from a user reporting prompts they did not start.

## Preconditions

- Read access to SigninLogs, AADNonInteractiveUserSignInLogs, AuditLogs, AADUserRiskEvents.
- Graph PowerShell for containment.
- Note: with number matching enforced in Microsoft Authenticator, blind approval is harder but not impossible (attackers phone the user and read out the number). Treat any approval during a burst as compromise.

## Steps

1. Open a triage record. The password is presumed known to the attacker from here on.

2. Build the burst timeline for the user.
```kql
SigninLogs
| where TimeGenerated > ago(2d)
| where UserPrincipalName =~ "<upn>"
| where ResultType in ("0", "500121", "50074", "50076")
| project TimeGenerated, IPAddress, Country = tostring(LocationDetails.countryOrRegion), AppDisplayName,
          ResultType, Detail = tostring(Status.additionalDetails), DeviceId = tostring(DeviceDetail.deviceId), UserAgent
| sort by TimeGenerated asc
```
Key question: is there a ResultType `0` from the same IP as the denials? If yes, a prompt was approved.

3. Check for the user's own report.
```kql
AADUserRiskEvents
| where TimeGenerated > ago(2d)
| where UserPrincipalName =~ "<upn>"
| project TimeGenerated, RiskEventType, RiskLevel, IpAddress, DetectionTimingType
```

4. Is the same IP pushing other users?
```kql
SigninLogs
| where TimeGenerated > ago(2d)
| where IPAddress in ("<ip1>", "<ip2>")
| summarize Denials = countif(ResultType == "500121"), Successes = countif(ResultType == "0"), Users = make_set(UserPrincipalName, 50) by IPAddress
```

5. If any success: run steps 5 and 6 of [impossible-travel-suspicious-signin](impossible-travel-suspicious-signin.md) to check for new MFA methods, consents and inbox rules.

6. Contain.
```powershell
Connect-MgGraph -Scopes "User.ReadWrite.All","UserAuthenticationMethod.ReadWrite.All"
Get-MgUserAuthenticationMethod -UserId <upn>     # record before changes
Revoke-MgUserSignInSession -UserId <upn>
```
Then the service desk resets the password after identity verification (the password is burned whether or not a prompt was approved). ⚠️ If a prompt was approved and the attacker is active: `Update-MgUser -UserId <upn> -AccountEnabled:$false`.

7. Find where the password came from: check EmailEvents for phishing delivered to the user in the last 14 days.
```kql
EmailEvents
| where Timestamp > ago(14d)
| where RecipientEmailAddress =~ "<upn>"
| where ThreatTypes has "Phish" or (DeliveryAction == "Delivered" and UrlCount > 0)
| project Timestamp, SenderFromAddress, Subject, DeliveryAction, ThreatTypes, NetworkMessageId
| take 50
```

## Verification

- No 500121 or 0 results from the attacker IPs after the password reset time.
- Authentication methods list matches what the user confirms.

## Rollback

Re-enable the account only after password reset and MFA re-registration are confirmed by the service desk.

## Evidence to keep

- Burst timeline export (step 2), risk events (step 3), campaign check (step 4).
- Authentication method list before and after; password reset ticket id.

## Escalate when

- Any prompt was approved (ResultType 0 from the attacker IP).
- More than one user targeted from the same IP or within the same hour.
- The user is privileged.
Use the [escalation note](../templates/escalation-note.md).
