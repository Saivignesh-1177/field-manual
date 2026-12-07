---
title: Privilege Escalation in Cloud
role: soc-analyst
type: runbook
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Privilege Escalation in Cloud

Confirm whether an identity gave itself or another identity more cloud privilege outside the approved process, and stop the new privilege from being used.

Use when: an alert fires on a new Entra ID directory role, an Azure RBAC Owner or User Access Administrator assignment, IAM policy attachment, new access keys, or a trust policy change in AWS. ATT&CK: T1098.003 (additional cloud roles), T1098.001 (additional cloud credentials), with T1078.004.

## Trigger

Sentinel analytics on AuditLogs or AzureActivity, GuardDuty IAM findings, Security Hub, or a CloudTrail-based rule on IAM write events.

## Preconditions

- Read access to AuditLogs and AzureActivity; `az` signed in with Reader at the relevant scope.
- AWS CLI v2 with a read-only security audit role in the affected account (`aws sts get-caller-identity` to confirm which).
- The change calendar or PIM approval records so you can match changes to tickets.
- Containment beyond deactivating a single access key or revoking one user's sessions is done by IR or the cloud platform team.

## Steps

### Entra ID directory roles

1. Find role changes.
```kql
AuditLogs
| where TimeGenerated > ago(7d)
| where Category == "RoleManagement"
| where OperationName has "member to role"
| extend Actor = coalesce(tostring(InitiatedBy.user.userPrincipalName), tostring(InitiatedBy.app.displayName)),
         Target = tostring(TargetResources[0].userPrincipalName), Role = tostring(TargetResources[0].modifiedProperties)
| project TimeGenerated, OperationName, Actor, Target, Role, Result
```
Match each change to a PIM approval or change ticket. Direct (non-PIM) permanent assignments of Global Administrator, Privileged Role Administrator or Application Administrator are high severity by default.

2. Check the actor's sign-in that made the change (run step 2 of [impossible-travel-suspicious-signin](impossible-travel-suspicious-signin.md) for the actor).

### Azure RBAC

3. Find role assignment writes and who made them.
```kql
AzureActivity
| where TimeGenerated > ago(7d)
| where OperationNameValue =~ "MICROSOFT.AUTHORIZATION/ROLEASSIGNMENTS/WRITE"
| where ActivityStatusValue in~ ("Success", "Succeeded")
| project TimeGenerated, Caller, CallerIpAddress, _ResourceId, Properties
| sort by TimeGenerated desc
```
4. See what the target now holds.
```bash
az role assignment list --assignee <object-id-or-upn> --all -o table
```

### AWS IAM

5. Pull IAM write events. Run per event name of interest: `AttachUserPolicy`, `AttachRolePolicy`, `PutUserPolicy`, `PutRolePolicy`, `CreatePolicyVersion`, `SetDefaultPolicyVersion`, `AddUserToGroup`, `CreateAccessKey`, `CreateLoginProfile`, `UpdateLoginProfile`, `UpdateAssumeRolePolicy`.
```bash
aws cloudtrail lookup-events --region us-east-1 --lookup-attributes AttributeKey=EventName,AttributeValue=AttachUserPolicy --start-time <iso8601> --output json
aws cloudtrail lookup-events --region us-east-1 --lookup-attributes AttributeKey=Username,AttributeValue=<iam-user-or-role-session> --start-time <iso8601> --output json
```
IAM is a global service; its events are recorded in us-east-1.

6. Current state of the target.
```bash
aws iam list-attached-user-policies --user-name <iam-user>
aws iam list-user-policies --user-name <iam-user>
aws iam list-groups-for-user --user-name <iam-user>
aws iam list-access-keys --user-name <iam-user>
aws iam get-access-key-last-used --access-key-id <access-key-id>
```

7. Contain (pre-approved: one access key). Read state first (step 6), then:
   ⚠️ `aws iam update-access-key --user-name <iam-user> --access-key-id <access-key-id> --status Inactive`
   Deactivate rather than delete so the key id stays in evidence. Detaching policies, revoking role sessions and removing Azure or Entra assignments go to IR or the cloud platform team with your escalation note. For reference, the commands they will use:
   - `aws iam detach-user-policy --user-name <iam-user> --policy-arn <policy-arn>`
   - `az role assignment delete --assignee <object-id> --role "<role-name>" --scope <scope>`
   - Entra: remove the assignment in PIM or `Remove-MgRoleManagementDirectoryRoleAssignment -UnifiedRoleAssignmentId <id>`

8. Check what the new privilege was used for between grant and containment.
```kql
AzureActivity
| where TimeGenerated > datetime(<grant-time>)
| where Caller =~ "<target-upn-or-object-id>"
| summarize count() by OperationNameValue, ActivityStatusValue
```
```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=AccessKeyId,AttributeValue=<access-key-id> --start-time <grant-time-iso8601> --output json
```

## Decide

| Finding | Verdict | Action |
|---|---|---|
| Matches an approved PIM request or change ticket | Benign true positive | Close, link the ticket |
| No ticket, actor is a known admin, normal device and IP | Policy violation | Escalate to SOC lead and IAM; no containment unless use is suspicious |
| No ticket and actor sign-in suspicious, or new keys used from unknown IP | True positive, compromise | Contain step 7, escalate now |

## Verification

- `aws iam list-access-keys --user-name <iam-user>` shows the key Inactive.
- No new events from the key or target after containment (step 8 queries re-run).

## Rollback

`aws iam update-access-key --user-name <iam-user> --access-key-id <access-key-id> --status Active` only with IR approval after the owner confirms the key is not exposed.

## Evidence to keep

- Role change events (steps 1, 3, 5) with raw JSON, current state listings (steps 4, 6), usage after grant (step 8), the matching ticket or a note that none exists.

## Escalate when

- Any unapproved privileged assignment, any new access key or login profile without a ticket, or any trust policy change on a role.
- Always for the AWS root user, Entra Global Administrator, or Azure Owner at management group or subscription scope.
