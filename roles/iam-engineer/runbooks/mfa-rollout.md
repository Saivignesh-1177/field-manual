# Runbook: MFA rollout and strengthening

Purpose: move a user population from no MFA or weak MFA (SMS, voice, push without number matching) to enforced MFA, with phishing-resistant methods for privileged users, without a help desk flood.
Use when: first MFA rollout, migrating from per-user MFA or security defaults to conditional access, removing SMS/voice, or rolling out passkeys/FIDO2.

Owner: IAM engineering. Partners: service desk, endpoint team, comms. Anchors: NIST SP 800-53 IA-2(1), IA-2(2), IA-2(8), IA-5; NIST SP 800-63B-4 (authenticator assurance levels, final July 2025: https://csrc.nist.gov/pubs/sp/800/63/b/4/final); ISO/IEC 27001:2022 A.8.5; SOC 2 CC6.1; PCI DSS 4.0.1 8.4.1, 8.4.2, 8.4.3, 8.5.1; CIS Controls v8 6.3, 6.4, 6.5.

---

## Trigger
- Approved project or [decision record](../../../shared/decision-record.md) to enforce or strengthen MFA.

## Preconditions
- Break-glass accounts in place and excluded ([runbook](break-glass-account-use.md)).
- Target method policy agreed (table below).
- Service desk trained on Temporary Access Pass (TAP) issuance and identity verification for resets.
- Inventory of service accounts that sign in as users (these break under MFA and must move to [workload identity](../templates/service-identity-standard.md) or get an exception).
- Licences: Entra ID P1 minimum for CA; P2 for risk-based policies.

## Target method policy

| Population | Allowed methods | Not allowed |
|---|---|---|
| T0/T1 admins | FIDO2 security key, passkey (device-bound in Authenticator), Windows Hello for Business, certificate-based auth | Everything else for admin sign-in |
| All employees | Passkeys, Authenticator push with number matching and app context, WHfB, FIDO2 | SMS, voice (after migration) |
| Frontline / shared devices | FIDO2 key or TAP + WHfB on kiosk; SMS only by exception | |
| Guests | Their home tenant MFA (trusted via cross-tenant access settings) or your tenant's Authenticator | |

## Steps

### Phase 0: baseline (week 0)
1. Current registration state:
   ```powershell
   Connect-MgGraph -Scopes "AuditLog.Read.All","UserAuthenticationMethod.Read.All","Policy.Read.All"
   $reg = Get-MgReportAuthenticationMethodUserRegistrationDetail -All
   $reg | Group-Object IsMfaRegistered | Select-Object Name, Count
   $reg | Where-Object { $_.IsAdmin -and -not ($_.MethodsRegistered -contains 'fido2' -or $_.MethodsRegistered -contains 'windowsHelloForBusiness' -or $_.MethodsRegistered -contains 'passKeyDeviceBound' -or $_.MethodsRegistered -contains 'passKeyDeviceBoundAuthenticator') } | Select-Object UserPrincipalName, MethodsRegistered
   ```
2. Current enforcement: security defaults on? Per-user MFA in use? Existing CA policies?
   ```powershell
   Get-MgPolicyIdentitySecurityDefaultEnforcementPolicy | Select-Object IsEnabled
   Get-MgPolicyAuthenticationMethodPolicy | Select-Object -ExpandProperty AuthenticationMethodConfigurations | Select-Object Id, State
   Get-MgIdentityConditionalAccessPolicy -All | Select-Object DisplayName, State
   ```
3. Legacy auth usage (will break under MFA):
   ```kusto
   SigninLogs
   | where TimeGenerated > ago(30d) and ResultType == "0"
   | where ClientAppUsed !in ("Browser", "Mobile Apps and Desktop clients")
   | summarize Count = count(), LastSeen = max(TimeGenerated) by UserPrincipalName, ClientAppUsed, AppDisplayName
   ```
   Okta:
   ```bash
   curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users?filter=status%20eq%20%22ACTIVE%22&limit=200" | jq -r '.[].id' | while read id; do
     n=$(curl -s -H "Authorization: SSWS $OKTA_TOKEN" "$OKTA/api/v1/users/$id/factors" | jq 'length'); echo "$id $n"; done | awk '$2==0'
   ```
4. Record baseline numbers in the ticket: % registered, % admins phishing-resistant, legacy auth users.

### Phase 1: prepare (weeks 1-2)
1. Enable target methods in the authentication methods policy (portal: Entra > Protection > Authentication methods). Enable TAP for the service desk to bootstrap users. Turn on number matching and app context display (now default for Authenticator push).
2. Create CA-BASE-05 (secure registration) in report-only, then enforce: registration from untrusted locations requires MFA or TAP. See [CA design](../templates/conditional-access-policy-design.md).
3. Create CA-BASE-01 (block legacy auth) in report-only. Work the legacy auth list to zero or exceptions.
4. Run a registration campaign (Entra registration campaign nudge for Authenticator, or comms with a deadline). Pilot group first: IT and security staff.

### Phase 2: enforce in rings (weeks 3-8)
Ring sizes, gates, the 48 h watch and the 14-day deadline in Phase 3 are suggested defaults, tune to your environment.

| Ring | Who | Gate to proceed |
|---|---|---|
| 0 | IAM, security, IT (~2%) | 7 days, < 1 support ticket per 20 users |
| 1 | Admins (T0/T1): phishing-resistant enforced via CA-ADM-01 | All admins registered FIDO2/passkey/WHfB; break-glass tested |
| 2 | Early adopters / one department per week (~10-20%) | Registration > 95% in ring; help desk volume manageable |
| 3 | Everyone else | Registration > 97% overall |

For each ring:
1. Add ring group to CA-BASE-02 include (or remove ring from a temporary exclusion group) ⚠️.
   ```powershell
   New-MgGroupMember -GroupId <ring-group-id> -DirectoryObjectId <user-id>          # add one user to a ring
   ```
2. Watch for 48 h:
   ```kusto
   SigninLogs
   | where TimeGenerated > ago(2d)
   | mv-expand CAP = ConditionalAccessPolicies
   | where tostring(CAP.displayName) startswith "CA-BASE-02"
   | summarize Success = countif(ResultType == "0"), MfaInterruptOrFail = countif(ResultType in ("50074", "50076", "500121")) by bin(TimeGenerated, 1h)
   ```
3. Okta equivalent: add ring group to an authentication policy rule requiring 2 factor types, placed above the catch-all rule.

### Phase 3: remove weak methods (weeks 8-12)
1. Find users whose only method is SMS/voice:
   ```powershell
   $reg | Where-Object { $_.MethodsRegistered.Count -gt 0 -and -not ($_.MethodsRegistered | Where-Object { $_ -notin 'mobilePhone','alternateMobilePhone','officePhone' }) } | Select-Object UserPrincipalName
   ```
2. Targeted comms with 14-day deadline; service desk offers TAP-assisted registration.
3. Disable SMS and voice in the authentication methods policy for all users except an exception group ⚠️ (portal or `Update-MgPolicyAuthenticationMethodPolicyAuthenticationMethodConfiguration`; review the body in a test tenant first).
4. Okta: deactivate SMS/voice authenticators in Security > Authenticators after enrolment policies stop offering them.

### Phase 4: harden (ongoing)
- Pilot token protection and compliant-device requirements (CA-DEV-01/02).
- Move employees toward passkeys; track phishing-resistant share as a metric.
- Monthly: MFA coverage, method mix, TAP issuances (spike = social engineering attempts at the help desk).

## Verification
- [ ] MFA coverage (README metric 1) at 100% of enabled members, with exceptions listed.
- [ ] Admin phishing-resistant coverage 100%; CA-ADM-01 enforced, not report-only.
- [ ] Legacy auth successful sign-ins = 0 in last 14 days (except approved exceptions).
- [ ] SMS/voice disabled outside exception group.
- [ ] Help desk reset procedure requires identity verification before TAP issuance (call-back to HR number or manager confirmation).

## Rollback
- Ring causes outage: remove the ring group from the CA include (or set the policy to report-only):
  `Update-MgIdentityConditionalAccessPolicy -ConditionalAccessPolicyId <id> -State enabledForReportingButNotEnforced`
- User locked out: service desk issues one-time TAP after verification:
  `New-MgUserAuthenticationTemporaryAccessPassMethod -UserId <id> -BodyParameter @{ lifetimeInMinutes = 60; isUsableOnce = $true }`
- Method disabled too early: re-enable the method in the authentication methods policy for the affected group only.

## Evidence to keep
- Baseline and weekly coverage numbers.
- CA policy JSON at each state change, with change ticket IDs.
- Report-only impact results per ring.
- Exception list with expiry dates.
- Final coverage report for auditors (PCI DSS 8.4.x, SOC 2 CC6.1 sampling).
