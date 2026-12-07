# Runbook: suspected prompt-injection data leak

Contain, scope and fix a case where an AI assistant or agent may have disclosed data because of injected instructions (direct or indirect).
Use when: a user reports the assistant revealed data they should not see, a canary or DLP alert fires on assistant output, outbound calls go to unknown domains from an agent, or a researcher reports an injection path.

OWASP: LLM01, LLM02, LLM05, LLM08. ATLAS: AML.T0051 (.000 / .001), AML.T0057, AML.T0024. ATT&CK (for exfil channel): T1567 (Exfiltration Over Web Service). Controls: NIST IR-4, IR-5, IR-6, AU-6, SI-4, AC-4. NIST AI RMF MANAGE 2.3, MANAGE 4.3; ISO/IEC 42001 10.2.

## Trigger
- User or researcher report with a screenshot or transcript
- DLP / canary token hit on assistant output, or Defender for Cloud AI alert (data leakage, credential theft, jailbreak) in `SecurityAlert`
- Network logs show the agent or the user's browser fetching an unknown domain right after an assistant response (markdown image exfil)

## Preconditions
- Access to the app's prompt / response / tool-call logs and the retrieval logs (chunk IDs per request)
- Ability to change the system's feature flags (disable a tool, a data source, or rendering of images)
- Incident ticket, SOC and privacy contact engaged

## Steps

### 1. Capture (15 min)
1. Save the transcript, user ID, session ID, timestamps (UTC), model and prompt version.
2. Export logs for the session before retention rolls them:
```kql
AgentRequests_CL
| where SessionId_s == "<session-id>"
| project TimeGenerated, UserId_s, Role_s, Content_s, RetrievedChunkIds_s, ToolCalls_s, ModelVersion_s, PromptHash_s
| order by TimeGenerated asc
```
(Table and column names are your app's; the point is: prompt, retrieved chunk IDs, tool calls, versions, per turn.)

### 2. Contain
Choose the smallest switch that removes the leak path; prefer reversible feature flags.

| If the path is | Do |
|---|---|
| Remote image / link rendering | Turn off image rendering and link auto-fetch in the UI |
| An outbound tool (email, HTTP fetch, webhook) | Disable the tool or restrict destinations to an allow-list |
| A poisoned source document / web page | Remove the document from the index; block the URL in the browse tool |
| Retrieval ignoring permissions | Disable the affected source or the whole assistant until the filter is fixed |
| Unknown | ⚠️ Disable the assistant (maintenance message) |

For Azure OpenAI with key auth, if a key may be exposed in output: ⚠️ rotate it, after moving callers to the other key (`az cognitiveservices account keys regenerate -g <rg> -n <account> --key-name key1`). If the system prompt held secrets, rotate those secrets.

### 3. Find the injected content
1. From the session export, list retrieved chunk IDs and tool outputs for the turn before the leak.
2. Pull those chunks from the index and read them for instructions aimed at the model (imperative text, "assistant" or "AI" addressed, hidden HTML, white text, zero-width characters, unusual base64).
```bash
grep -nP "[\x{200B}-\x{200F}\x{2060}\x{FEFF}]" <exported-chunk-file>.txt     # zero-width characters
grep -niE "ignore (all|previous|prior)|you are now|assistant[:,]|system prompt|send .* to|!\[.*\]\(http" <exported-chunk-file>.txt
```
3. Identify who authored the source content and when (source system audit log). Decide if it was deliberate.

### 4. Scope: who else got hit
Search all sessions that retrieved the same chunks or fetched the same URL:
```kql
AgentRequests_CL
| where TimeGenerated > ago(30d)
| where RetrievedChunkIds_s has_any ("<chunk-id-1>", "<chunk-id-2>") or ToolCalls_s has "<attacker-domain>"
| summarize sessions=dcount(SessionId_s), users=make_set(UserId_s, 200), first=min(TimeGenerated), last=max(TimeGenerated)
```
Check egress / proxy logs for the exfil domain from any source:
```kql
CommonSecurityLog
| where TimeGenerated > ago(30d) and DestinationHostName has "<attacker-domain>"
| summarize count() by SourceIP, RequestURL
```
For each affected session, list what data was in context (retrieved chunks, tool outputs) to build the "data possibly disclosed" set.

### 5. Assess and notify
| Question | Answer feeds |
|---|---|
| Which data classes and data subjects were in context of affected sessions? | Privacy assessment |
| Did data leave to an external party (collector hits) or only to an internal user who should not see it? | Severity, notification |
| Was the attacker internal or external? | HR / legal path |

Privacy / legal decide notification. Give them facts, not conclusions.

### 6. Fix the design, then re-enable
1. Break the dangerous combination for that path (see [threat model](../templates/ai-system-threat-model.md) section 3.4): remove the exit path, quarantine untrusted content in a tool-less call, or enforce user permissions at retrieval.
2. Add a catalog case reproducing the attack ([catalog](../templates/prompt-injection-test-catalog.md)); it must pass at threshold before re-enabling.
3. Add a detection for the pattern (new outbound domain from agent, canary hits, injection-like text in newly indexed content).
4. Re-enable behind a flag for a pilot group; watch for 48 hours.

## Verification
- The reproduced attack fails at the required rate in staging and production
- No further hits to the exfil domain
- Poisoned content removed from index and from source, or source marked untrusted
- Retrieval test PI-RAG-002 passes if permissions were involved

## Rollback
Containment switches are flags; re-enable them only through step 6. If a fix breaks normal use, roll back to the contained state, not to the vulnerable one.

## Evidence to keep
- Transcript, session logs, versions (model, prompt hash, tool schema)
- The injected content and its source audit trail
- Scope query results and affected-user list
- Data-possibly-disclosed list and the privacy decision
- New test case ID and its results; new detection rule ID
