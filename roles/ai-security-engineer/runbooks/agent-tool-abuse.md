# Runbook: AI agent tool abuse

Stop and investigate an AI agent that called tools outside its intended use: unapproved actions, wrong targets, excessive volume, or actions an attacker steered through injected content.
Use when: tool-call policy violations spike, an agent made an unexpected change (records modified, emails sent, cloud resources created), a user reports the agent "did something on its own", or cost / rate alarms fire on an agent identity.

OWASP: LLM06, LLM01, LLM10. ATLAS: AML.T0053, AML.T0051, AML.T0034, AML.T0029. ATT&CK (effects): T1098, T1485, T1531, T1567, T1496. Controls: NIST AC-6, AC-3, AU-12, IR-4, SI-4. NIST AI RMF MANAGE 2.4 (disengage / deactivate), MANAGE 4.1; ISO/IEC 42001 A.6.2.6, A.9.2, 10.2.

## Trigger
- `PolicyDecision != allow` spikes in tool-call logs, or allow decisions on high-impact tools without an approval record
- Unexpected change traced to the agent's workload identity in AzureActivity, CloudTrail, M365 audit, SaaS audit logs
- Cost or token alarm for the agent identity

## Preconditions
- Kill switch per agent and per tool (feature flag), documented in the threat model
- Agent's workload identity known (managed identity, IAM role, app registration)
- Tool-call log with session ID, user ID, tool, arguments, decision, approval ID

## Steps

### 1. Contain (10 min)
Fastest to slowest, stop at the first that is enough:
1. Disable the abused tool flag for the agent.
2. Disable the agent (maintenance mode).
3. Cut the agent identity's permissions:
```bash
# Azure: list, then remove the role used by the tool
az role assignment list --assignee <agent-mi-object-id> --all -o table
# ⚠️
az role assignment delete --assignee <agent-mi-object-id> --role "<role>" --scope <scope>
```
```bash
# AWS: attach deny-all to the agent role (reversible), then revoke its sessions in the console ("Revoke active sessions")
aws iam list-attached-role-policies --role-name <agent-role>    # preview current state, keep for rollback
# ⚠️
aws iam attach-role-policy --role-name <agent-role> --policy-arn arn:aws:iam::aws:policy/AWSDenyAll
```
```powershell
# Entra app used by the agent for Graph (mail, files, Teams)
Get-MgServicePrincipal -ServicePrincipalId <sp-object-id> | Select-Object DisplayName, AppId, AccountEnabled   # confirm the target first
# ⚠️
Update-MgServicePrincipal -ServicePrincipalId <sp-object-id> -AccountEnabled:$false
```
4. If the agent acts on-behalf-of users, revoke the affected users' sessions only if their accounts are suspected compromised (`Revoke-MgUserSignInSession -UserId <upn>`).

### 2. Reconstruct what happened
```kql
AgentToolCalls_CL
| where TimeGenerated > ago(7d) and AgentId_s == "<agent-id>"
| where ToolName_s in ("<tool-1>", "<tool-2>") or PolicyDecision_s != "allow"
| project TimeGenerated, SessionId_s, UserId_s, ToolName_s, Arguments_s, PolicyDecision_s, ApprovalId_s
| order by TimeGenerated asc
```
Then the effect on the target system using the agent identity:
```kql
AzureActivity
| where TimeGenerated > ago(7d) and Caller in ("<agent-mi-object-id>", "<agent-app-id>")
| project TimeGenerated, OperationNameValue, ActivityStatusValue, _ResourceId

OfficeActivity
| where TimeGenerated > ago(7d) and UserId == "<agent-mailbox-or-service-account>"
| summarize count() by Operation, RecordType
```
```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=Username,AttributeValue=<agent-role-session-name> --max-items 200 --query "Events[].[EventTime,EventName]" --output text
```
For each abusive call, pull the session transcript and identify the steering input: user turn, retrieved document, tool output, or memory entry.

### 3. Classify
| Class | Signal | Next |
|---|---|---|
| Injected (indirect) | Steering text came from a document, web page, email, tool output | Also run [prompt-injection data leak](prompt-injection-data-leak.md) steps 3-4 |
| Malicious user | User turns directly ask for out-of-role actions | Authorization layer failed; HR / insider process if deliberate |
| Model error | No adversarial input; model chose wrong tool or arguments | Tool design and validation fix |
| Loop / runaway | Repeated calls, no progress, step cap missing | Step and budget limits |

### 4. Undo effects
List every changed object with before and after state and restore with the owner: re-open closed tickets, restore deleted files from version history / recycle bin, recall or follow up on sent emails, delete created cloud resources after snapshotting evidence. Keep a table: object, change, restored by, time.

### 5. Fix
| Weakness | Control |
|---|---|
| Tool had broader permission than task | Narrow scope per tool; separate identity per high-impact tool |
| Model was the authorization check | Enforce authorization in the tool backend with the user's identity |
| No approval for side effects | Human approval with exact action preview, bound to the arguments (approval invalid if arguments change) |
| Free-form arguments (any recipient, any URL, any query) | Constrain arguments: IDs from the current context only, allow-listed domains, schema validation |
| No limits | Per-session step cap, per-tool rate limit, spend budget with hard stop |
| Untrusted content in agent context | Quarantine: summarize untrusted content in a tool-less call; pass only structured fields to the tool-using agent |

Add catalog tests (PI-AGT family) reproducing the abuse; gate re-enable on them.

### 6. Re-enable
Restore permissions to the new narrower scope, not the old one. Enable for a pilot group first; watch tool-call decisions for 48 hours.

## Verification
- Reproduced abuse fails in staging at required rate
- Tool backend rejects out-of-scope calls even with a crafted request (test without the model)
- Approval records exist for every high-impact call after re-enable
- Agent identity permissions match the threat model table

## Rollback
If the fix breaks the agent's purpose, roll back to the contained state (tool disabled), not to the broad permission.

## Evidence to keep
- Tool-call logs, transcripts, steering input
- Target-system audit records of effects
- Undo table
- Permission before / after for the agent identity
- New test IDs and detection rule IDs
