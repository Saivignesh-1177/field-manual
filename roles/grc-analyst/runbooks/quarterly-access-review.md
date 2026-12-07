# Runbook: Quarterly User Access Review

Purpose: prove every account on an in-scope system belongs to someone who still needs it, at the right level, and remove what does not.
Use when: the quarterly review date arrives for in-scope systems (SOC 2 CC6.2/CC6.3, ISO 5.18, NIST AC-2, HIPAA 164.308(a)(4)(ii)(C), PCI DSS 7.2.4 at least every six months and 7.2.5.1 for system accounts).

## Trigger

- First business day of the quarter (calendar entry), or
- Ad-hoc after an incident, reorganisation, or merger.

## Preconditions

- [ ] In-scope system list current (from the asset inventory) with a named system owner per system.
- [ ] HR export of active workers (employees and contractors) with manager, department, status, end date.
- [ ] Read access to each system's user and role listing, or an IAM Engineer assigned to export it.
- [ ] Review ticket template ready (one ticket per system).
- [ ] Reviewer is never reviewing their own access: their own entitlements are reviewed by their manager or a peer.

## Steps

1. **Open tickets.** One per system, assigned to the system owner, due in 10 business days. Record the review period and the "as of" timestamp of the export.

2. **Export entitlements** (as of the same date for every system). Save raw output, hash it.

   Entra ID users, status and last sign-in:
   ```powershell
   Connect-MgGraph -Scopes "User.Read.All","AuditLog.Read.All","Directory.Read.All"
   Get-MgUser -All -Property Id,UserPrincipalName,AccountEnabled,UserType,EmployeeId,SignInActivity |
     Select-Object UserPrincipalName,AccountEnabled,UserType,EmployeeId,@{n='LastSignIn';e={$_.SignInActivity.LastSignInDateTime}} |
     Export-Csv .\entra-users-$(Get-Date -Format yyyy-MM-dd).csv -NoTypeInformation
   ```
   Members of an Entra group that grants app access:
   ```powershell
   Get-MgGroupMember -GroupId <group-id> -All |
     Select-Object Id,@{n='UPN';e={$_.AdditionalProperties.userPrincipalName}} |
     Export-Csv .\app-<name>-members.csv -NoTypeInformation
   ```
   Azure RBAC for a subscription:
   ```bash
   az role assignment list --subscription <subscription-id> --all --include-inherited \
     --query "[].{principal:principalName,type:principalType,role:roleDefinitionName,scope:scope}" -o tsv > azure-rbac.tsv
   ```
   AWS IAM Identity Center assignments for one permission set and account:
   ```bash
   aws sso-admin list-account-assignments --instance-arn <instance-arn> \
     --account-id <account-id> --permission-set-arn <permission-set-arn> > aws-assignments-<account-id>.json
   ```
   AWS IAM users (should be few):
   ```bash
   aws iam get-credential-report --query Content --output text | base64 -d > aws-cred-report.csv
   ```
   GitHub organisation members and roles:
   ```bash
   gh api "orgs/<org>/members?role=admin" --paginate --jq '.[].login' > gh-admins.txt
   gh api "orgs/<org>/members" --paginate --jq '.[].login' > gh-members.txt
   ```
   Kubernetes cluster-wide bindings:
   ```bash
   kubectl get clusterrolebindings -o json > k8s-crb.json
   ```

3. **Check completeness.** Compare the export row count to the count shown in the system's admin console or a second API call. Note both numbers in the ticket.

4. **Pre-process before sending to reviewers.** Join each export to the HR file on employee ID or email. Flag:

   Due dates, chase days, the 90-day dormancy rule and the 2% reversal threshold in this runbook are suggested defaults, tune to your environment.

   | Flag | Rule | Default action |
   |---|---|---|
   | Leaver | Not in HR active list, or end date passed | Remove now, do not wait for reviewer |
   | Dormant | No sign-in for 90 days | Reviewer must justify or remove |
   | Privileged | Admin, owner, or write-to-prod role | Reviewer must justify each |
   | Mover | Department changed since last review | Reviewer must confirm role still needed |
   | Non-human | Service, app or workload identity | Must show named owner; review with owner |
   | Unknown | No HR match and not a known service identity | Treat as leaver until proven otherwise |

5. **Remove clear leavers immediately** through the normal deprovisioning path (see the IAM leaver process). ⚠️ Destructive. Dry-run first by listing what will be disabled:
   ```powershell
   $leavers = Import-Csv .\flagged-leavers.csv
   $leavers | ForEach-Object { Get-MgUser -UserId $_.UserPrincipalName -Property UserPrincipalName,AccountEnabled | Select-Object UserPrincipalName,AccountEnabled }
   ```
   Then disable (do not delete; deletion follows the retention process):
   ```powershell
   $leavers | ForEach-Object { Update-MgUser -UserId $_.UserPrincipalName -AccountEnabled:$false }
   ```

6. **Send to reviewer.** Attach the processed file. The system owner marks every row Keep or Remove, with a reason for every privileged and dormant Keep. Bulk "approve all" without row decisions is rejected.

7. **Chase.** Reminder at day 5 and day 8. At day 10, escalate to the owner's manager and log the delay.

8. **Execute removals.** IAM or the system admin removes every Remove row within 5 business days of the decision and records the change ticket ID per row.

9. **Verify removals.** Re-export the affected systems and confirm every Remove row is gone. Attach the re-export.

10. **Close.** GRC checks the ticket has: export with timestamp and hash, completeness check, flagged file, reviewer decisions with date, removal tickets, verification export. Then closes.

## Verification

- Every in-scope system has a closed ticket for the quarter.
- Zero leaver accounts remain in the verification export.
- Every privileged Keep has a reason.
- Completion within due date (metric: access review completion on time, target 100%).

## Rollback

If a needed account was removed in error: the user requests access through the normal access request path with urgent priority; the system owner approves; IAM restores. Record it in the review ticket as a review error and count it. More than 2% of removals reversed in a quarter means reviewers are being given poor data: improve step 4.

## Evidence to keep

| Item | Format |
|---|---|
| Raw exports with timestamp and SHA-256 | CSV / JSON |
| Completeness check (two counts) | Ticket comment |
| Processed file with flags | CSV |
| Reviewer decisions with name of role, date | Ticket or signed file |
| Removal change tickets | Ticket IDs per row |
| Verification re-export | CSV with hash |
| Late or skipped reviews with escalation record | Ticket |

## Worked example (summary line for the metrics pack)

> Fictional. Q4 2026: 18 in-scope systems, 3,412 entitlements reviewed, 61 removals (14 leavers auto-removed in step 5, 29 dormant, 18 excess privilege), 2 removals reversed (0.3%), 17 of 18 reviews closed on time; the late one (CRM) closed 3 days over with escalation recorded.
