# Runbook: lost or stolen device

Contain access from a lost laptop or phone, decide whether data was exposed, and record enough to answer "was this a reportable breach?".

Use when: a user, manager or the service desk reports a company laptop, phone, tablet or removable media lost or stolen, or a device is seized at a border.

| Field | Value |
|---|---|
| Owner | Information Security Analyst |
| Partners | Service desk (replacement), IAM (sessions), Privacy / Legal (notification decision) |
| SLA | Sessions revoked and device locked within 1 h of report (suggested default, tune to your environment; same for the 24 h wipe wait in step 7) |
| Controls | NIST SP 800-53 IR-4, IR-6, MP-5, SC-28, AC-19; ISO/IEC 27001:2022 A.5.26, A.8.1, A.7.9; HIPAA 45 CFR 164.310(d)(1), 164.312(a)(2)(iv) |

## Trigger

- User report, police report, travel desk report, or device found by MDM as reported stolen.

## Preconditions

- [ ] Intune (or other MDM) role able to lock and wipe: Intune Administrator or a custom role with remote tasks.
- [ ] Graph scopes: `DeviceManagementManagedDevices.Read.All`, `DeviceManagementManagedDevices.PrivilegedOperations.All` for lock/wipe, `User.ReadWrite.All` for session revoke, `BitlockerKey.ReadBasic.All` for key metadata.
- [ ] Contact for Privacy / Legal.

## Steps

1. **Record the facts** (ticket): user, device type, when last seen and where, how lost (left behind, theft, break-in, border seizure), police report number if theft, was the device powered off, locked, or open when lost.
2. **Legal hold check.** Ask Legal / IR whether the user or device is under legal hold or an open investigation. If yes, do not wipe: lock only and record the decision.
3. **Identify the device.**
   ```powershell
   Connect-MgGraph -Scopes "DeviceManagementManagedDevices.Read.All","User.Read.All"
   Get-MgDeviceManagementManagedDevice -Filter "userPrincipalName eq '<user@contoso.example>'" |
     Select-Object Id, AzureADDeviceId, DeviceName, SerialNumber, OperatingSystem, IsEncrypted, ComplianceState, LastSyncDateTime
   ```
4. **Revoke sessions** so tokens cached on the device stop working.
   ```powershell
   Connect-MgGraph -Scopes "User.ReadWrite.All"
   # ⚠️ Signs the user out everywhere, including their other devices
   Revoke-MgUserSignInSession -UserId <user@contoso.example>
   ```
   Also disable the Entra device object so the device can no longer satisfy device-based conditional access:
   ```powershell
   Connect-MgGraph -Scopes "Device.ReadWrite.All"
   $dev = Get-MgDevice -Filter "deviceId eq '<azure-ad-device-id>'"
   # ⚠️
   Update-MgDevice -DeviceId $dev.Id -AccountEnabled:$false
   ```
   Reset the password if the device was unlocked when lost, or the user wrote the password down with the device.
5. **Lock the device.**
   ```powershell
   Connect-MgGraph -Scopes "DeviceManagementManagedDevices.PrivilegedOperations.All"
   # ⚠️
   Lock-MgDeviceManagementManagedDeviceRemote -ManagedDeviceId <managed-device-id>
   ```
   For a phone, also ask the user to mark it lost in the platform's find-my service (this shows a message with a contact number).
6. **Confirm encryption** at the time of loss.
   - Windows: `IsEncrypted` from step 3, plus recovery key presence:
     ```powershell
     Get-MgInformationProtectionBitlockerRecoveryKey -Filter "deviceId eq '<azure-ad-device-id>'" | Select-Object Id, CreatedDateTime, VolumeType
     ```
   - macOS: FileVault status in the MDM compliance report, and that an escrowed key exists.
   - Phones: managed device with passcode compliance = encrypted at rest on current iOS and Android.
   Save screenshots or exports. This is the single most important piece of evidence for the notification decision.
7. **Wipe decision.**

   | Condition | Action |
   |---|---|
   | Legal hold or investigation | Lock only. Do not wipe. |
   | Theft confirmed, or border seizure | ⚠️ Wipe now |
   | Lost, encrypted, compliant, likely to be found (left in a taxi, office) | Lock, wait up to 24 h, then wipe if not recovered |
   | Encryption unknown or off | ⚠️ Wipe now and escalate to Privacy / Legal (step 9) |
   | Personal device (BYOD) with app protection only | Selective wipe of org data only; never full wipe a personal device |

   ```powershell
   # ⚠️⚠️ Irreversible. Re-read the legal hold answer before running.
   Clear-MgDeviceManagementManagedDevice -ManagedDeviceId <managed-device-id>
   ```
   The wipe runs on next check-in. A device that never comes online is never wiped, which is why encryption and session revocation matter more than the wipe.
8. **Check for use after loss.** Look for sign-ins from that device after the loss time:
   ```kql
   SigninLogs
   | where TimeGenerated > datetime(<loss-time-utc>)
   | where DeviceDetail.deviceId == "<azure-ad-device-id>"
   | project TimeGenerated, UserPrincipalName, AppDisplayName, IPAddress, ResultType
   ```
   Any successful sign-in after loss is escalation to Incident Responder.
9. **Data exposure assessment.** Write a short statement: what data classes were on the device (local sync folders, email cache, downloads), encryption state, whether any use after loss was seen. Send to Privacy / Legal when: encryption was off or unknown, use after loss was seen, or the device held regulated data (health, card, personal data in scope of breach laws) without verified encryption. They own the notification decision.
10. **Asset record.** Set lifecycle state `lost` (or `stolen`), link ticket and police report. Re-enable or remove the Entra device object once replaced.
11. **Replacement.** Service desk issues a new device. User re-registers MFA methods if the phone was an authenticator: IAM confirms old methods are removed.

## Verification

- [ ] No successful sign-in with that device ID after revocation time.
- [ ] Entra device object disabled.
- [ ] MDM shows lock (and wipe, if issued) as pending or completed.
- [ ] Old authenticator registration removed from the user if the phone was lost.
  ```powershell
  Get-MgUserAuthenticationMethod -UserId <user@contoso.example>
  ```

## Rollback

| Action | Undo |
|---|---|
| Device found before wipe | Unlock via MDM passcode reset or recovery key; `Update-MgDevice -DeviceId <object-id> -AccountEnabled:$true`; set asset state back to `in use` after inspection for tampering |
| Device found after wipe | Re-enrol through Autopilot / ADE; restore from OneDrive / cloud sync |
| Revoked sessions | No undo needed; user signs in again |

## Evidence to keep

- Ticket with timeline (loss, report, revoke, lock, wipe times in UTC).
- Encryption evidence export or screenshot from step 6.
- MDM action history for lock / wipe.
- KQL result for use after loss.
- Data exposure statement and the Privacy / Legal decision.
- Police report number (theft).
