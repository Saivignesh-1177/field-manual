---
title: Impossible Travel and Suspicious Sign-in
role: soc-analyst
type: runbook
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Impossible Travel and Suspicious Sign-in

Decide whether an unusual Entra ID sign-in is the real user or an attacker holding valid credentials or a stolen token, and contain if needed.

Use when: an atypical travel, impossible travel, unfamiliar sign-in properties, anomalous token or risky sign-in alert fires for a user. ATT&CK: T1078.004, often preceded by T1566 or T1110.

## Trigger

Alert from Entra ID Protection, Defender for Cloud Apps or a Sentinel analytics rule naming a user and one or more IPs.

## Preconditions

- Read access to SigninLogs, AADNonInteractiveUserSignInLogs and AuditLogs in Sentinel (or Defender XDR advanced hunting).
- Graph PowerShell with `User.ReadWrite.All` and `UserAuthenticationMethod.ReadWrite.All` for containment, or the equivalent admin role.
- Corporate egress IP list and VPN provider ranges to hand.

## Steps

1. Open an [alert triage record](../templates/alert-triage-record.md). Note the user, IPs and alert time.

2. Pull the user's sign-ins for 7 days, both tables.
```kql
union SigninLogs,
      (AADNonInteractiveUserSignInLogs | extend LocationDetails = parse_json(LocationDetails), DeviceDetail = parse_json(DeviceDetail))
| where TimeGenerated > ago(7d)
| where UserPrincipalName =~ "<upn>"
| extend Loc = LocationDetails, Dev = DeviceDetail
| project TimeGenerated, Type, IPAddress, Country = tostring(Loc.countryOrRegion), City = tostring(Loc.city),
          AppDisplayName, ResultType, ConditionalAccessStatus, AuthenticationRequirement,
          RiskLevelDuringSignIn, DeviceId = tostring(Dev.deviceId), TrustType = tostring(Dev.trustType),
          OS = tostring(Dev.operatingSystem), UserAgent
| sort by TimeGenerated asc
```

3. Compare the suspect sign-in with the user's baseline. Benign signals: corporate or known VPN egress IP, compliant or hybrid-joined device id the user has used before, same OS and browser, a travel ticket. Suspicious signals: hosting or anonymiser IP, no device id, new user agent, `singleFactorAuthentication` satisfied by a token claim when the user normally does MFA, sign-in to Exchange or Graph shortly after.

4. Check the suspect IP across the tenant.
```kql
SigninLogs
| where TimeGenerated > ago(14d)
| where IPAddress == "<suspect-ip>"
| summarize Attempts = count(), Successes = countif(ResultType == "0"), Users = make_set(UserPrincipalName, 50)
```
More than one user: treat as a campaign and go to step 9 after containment.

5. Check what happened after the suspect sign-in.
```kql
AuditLogs
| where TimeGenerated between (datetime(<suspect-signin-time>) .. now())
| where tostring(InitiatedBy.user.userPrincipalName) =~ "<upn>"
| project TimeGenerated, OperationName, Result, TargetResources
```
Look for "User registered security info", app consent, role changes, password changes.

6. Check mailbox activity from the suspect IP (inbox rules are the usual BEC persistence).
```kql
OfficeActivity
| where TimeGenerated > datetime(<suspect-signin-time>)
| where UserId =~ "<upn>"
| where ClientIP startswith "<suspect-ip>" or Operation in ("New-InboxRule", "Set-InboxRule", "UpdateInboxRules", "Set-Mailbox")
| project TimeGenerated, Operation, ClientIP, Parameters
```
`ClientIP` can include a port suffix, hence `startswith`.

7. Confirm with the user out of band: phone number from the directory or their manager, never by replying to the user's mailbox or Teams account.

8. Decide.

| Finding | Verdict | Action |
|---|---|---|
| Known device, corporate or approved VPN IP, user confirms | Benign true positive | Close, send tuning feedback if repeat |
| Suspect sign-in failed only (no ResultType 0) | True positive, attempt | Confirm MFA and password state, watch list 48 h, block IP if campaign |
| Suspect sign-in succeeded, no follow-on activity | True positive | Contain (step 9), escalate if privileged |
| Succeeded plus MFA method, consent, inbox rule or role change | True positive, compromise | Contain (step 9), escalate now |

9. Contain (pre-approved). Record prior state first.
```powershell
Connect-MgGraph -Scopes "User.ReadWrite.All","UserAuthenticationMethod.ReadWrite.All"
Get-MgUser -UserId <upn> -Property AccountEnabled | Format-List        # record prior state
Get-MgUserAuthenticationMethod -UserId <upn>                           # list methods, note ids and created times
Revoke-MgUserSignInSession -UserId <upn>
```
⚠️ If the attacker is still active or the user is privileged, also disable the account:
```powershell
Update-MgUser -UserId <upn> -AccountEnabled:$false
```
Remove only authentication methods the user confirms they did not add (use the matching `Remove-MgUserAuthentication<Method>Method` cmdlet for that method type, or the Entra admin center). Password reset with MFA re-registration is done by the service desk after identity is verified.

10. If a campaign: hand the IP list to the incident responder for a Conditional Access named-location block; do not change CA policy yourself unless it is on your pre-approved list.

## Verification

- No successful sign-ins for the user after the revoke time from the suspect IP:
```kql
union SigninLogs, AADNonInteractiveUserSignInLogs
| where TimeGenerated > datetime(<revoke-time>)
| where UserPrincipalName =~ "<upn>"
| summarize count() by IPAddress, ResultType
```
- The suspicious MFA method is gone; inbox rules created by the attacker were removed by the mailbox owner team.

## Rollback

- `Update-MgUser -UserId <upn> -AccountEnabled:$true` once the incident responder or service desk confirms identity and credentials are reset.
- Session revocation needs no rollback; the user signs in again.

## Evidence to keep

- Query text and exported results for steps 2, 4, 5, 6 (CSV into the case evidence folder).
- Authentication method list before and after.
- Out-of-band confirmation record: who, how, when.

## Escalate when

- The user holds any privileged role, or the suspect IP succeeded for more than one user.
- Any follow-on activity in step 5 or 6.
- You cannot reach the user within 30 minutes and the sign-in succeeded.
Send an [escalation note](../templates/escalation-note.md) to the incident responder ([incident-responder](../../incident-responder/)).
