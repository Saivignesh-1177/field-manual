---
title: Ransomware First Hour
role: incident-responder
type: runbook
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Ransomware First Hour

Stops the spread, protects backups and preserves evidence during the first 60 minutes after ransomware is seen.

Use when: encryption, ransom notes, mass file renames, or shadow copy deletion are observed on one or more hosts.

ATT&CK: T1486 Data Encrypted for Impact, T1490 Inhibit System Recovery, often preceded by T1021.002 SMB/Windows Admin Shares and T1003 OS Credential Dumping.

## Trigger

- EDR alert for ransomware behavior, or user reports ransom note or unreadable files.
- Detection hits from the cheatsheet: shadow copy deletion (`vssadmin`, `wbadmin`, `bcdedit`) or rename bursts in `DeviceFileEvents`.

## Preconditions

- IR on-call has EDR (Defender for Endpoint or equivalent) isolation rights.
- Out-of-band comms channel from the [incident-response-plan](../templates/incident-response-plan.md) is reachable.
- Backup platform admin contact is known.
- Break-glass admin accounts exist and are not synced from on-premises AD.

## Steps

**Minute 0 to 10: command and comms**

1. Declare Sev 1. Name IC, technical lead, scribe. Start the [timeline](../templates/incident-timeline.md) and [chain of custody](../templates/evidence-chain-of-custody.md).
2. Move responder comms to the out-of-band channel. Assume the domain and email are readable by the attacker.
3. Page backup admin, identity admin, network on-call, counsel and the executive sponsor.

**Minute 10 to 25: stop the spread**

4. Find affected hosts. In Defender XDR advanced hunting:

   ```kusto
   DeviceFileEvents
   | where Timestamp > ago(6h) and ActionType == "FileRenamed"
   | summarize Renames = count(), FirstSeen = min(Timestamp) by DeviceName
   | where Renames > 200   // suggested default, tune to your environment
   | order by FirstSeen asc
   ```

   ```kusto
   DeviceProcessEvents
   | where Timestamp > ago(24h)
   | where FileName in~ ("vssadmin.exe", "wbadmin.exe", "bcdedit.exe", "wmic.exe")
   | where ProcessCommandLine has_any ("delete shadows", "shadowcopy delete", "delete catalog", "recoveryenabled no")
   | project Timestamp, DeviceName, AccountName, ProcessCommandLine, InitiatingProcessFileName, InitiatingProcessCommandLine
   ```

5. Isolate every affected host from the Defender device page with **Isolate device** (Full). Isolation keeps the EDR channel so you can still collect. Do not power off: memory may hold keys and the attacker's tooling.
6. Identify the accounts running the encryption or deletion (`AccountName` above). ⚠️ Disable them and revoke sessions (record each account's prior state in the timeline first):

   ```powershell
   Update-MgUser -UserId <upn> -AccountEnabled:$false
   Revoke-MgUserSignInSession -UserId <upn>
   ```

   For on-premises AD accounts, disable in AD (`Disable-ADAccount -Identity <sam-account-name> -WhatIf` to preview, then without `-WhatIf`) and confirm sync.
7. If spread is still growing after 10 minutes of host isolation, ask network on-call to block SMB (TCP 445) and RDP (TCP 3389) between server and workstation segments. The IC approves; this is disruptive.

**Minute 25 to 40: protect recovery**

8. Backup admin confirms: backup jobs and catalogs intact, immutability or vault lock on, admin console sessions reviewed, and backup admin credentials rotated from a clean device. For AWS Backup:

   ```bash
   aws backup describe-backup-vault --backup-vault-name <vault-name>   # check Locked and MinRetentionDays
   aws backup list-recovery-points-by-backup-vault --backup-vault-name <vault-name> --max-results 50
   ```

9. Pause scheduled backup jobs that would overwrite good copies with encrypted data, only if the platform lacks immutable retention. Record the decision.
10. Do not restore anything yet. Restoring into a network the attacker still controls re-infects.

**Minute 40 to 60: preserve and scope**

11. Collect from at least one patient-zero candidate and one encrypted server: memory image (EDR live response or retainer tool), ransom note, one encrypted file and its original if available, EDR timeline export. Hash and log each.
12. For cloud VMs, snapshot disks before any rebuild:

    ```bash
    aws ec2 create-snapshot --volume-id <volume-id> --description "IR-<case-id> ransomware <instance-id>"
    az snapshot create --resource-group <rg> --name ir-<case-id>-<vm> --source <disk-id>
    ```

13. Look for exfiltration before encryption (double extortion): large outbound transfers from file servers, use of archive tools (`rar.exe`, `7z.exe`) and sync tools in `DeviceProcessEvents` over the last 14 days.
14. Send the first [executive update](../templates/executive-status-update.md) and open the [notification decision record](../templates/notification-decision-record.md).

## Verification

- Rename and shadow-deletion queries return no new hosts for 30 minutes.
- Every affected host shows Isolated in the EDR console.
- Accounts used by the attacker show disabled and have no successful sign-ins after revocation.
- Backup admin has confirmed in writing that at least one clean, immutable restore point exists per critical system.

## Rollback

- Release isolation (**Release from isolation**) only after the host is rebuilt or forensics clears it.
- Re-enable accounts only after password reset, MFA re-registration from a clean device, and IC approval.
- Remove network blocks in stages with the network on-call, watching the detection queries.

## Evidence to keep

- Memory images, ransom notes, encrypted samples, EDR timelines (hashed, in chain of custody).
- Query results from steps 4 and 13 with the time they were run.
- Decision log entries for network blocks, backup pauses and any payment discussion.

## Escalate when

- More than one site or more than 10% of servers affected: engage the IR retainer and insurer immediately.
- Domain controllers or identity provider affected: treat identity as fully compromised; rebuild trust from break-glass accounts.
- Any discussion of paying: executive sponsor and counsel own it; sanctions screening is a legal question, not IR's.
- Evidence of data exfiltration: counsel within the hour.
