---
title: Case Closure
role: soc-analyst
type: template
version: 1.0
owner: <soc-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Case Closure

The closing statement for a case: verdict, evidence, actions, loose ends, and what should change.

Use when: you are about to close any case. This is also the checklist used for weekly QA sampling.

> A closed case is evidence. An auditor or a responder six months from now should understand it without asking you. Use one of the four verdicts only. If any containment is still in place, the case is not ready to close, or the hand-off to the owning team must be named.

## Template

```text
Case ID:          <case-id>
Closed by:        <handle>          Closed (UTC): <time>
Verdict:          <True positive | Benign true positive | False positive | Undetermined>
Classification:   <e.g. credential compromise, malware, policy violation, test activity>
ATT&CK:           <Txxxx.xxx or n/a>

1. Summary (3 to 5 sentences)
   What fired, what you checked, what you found, what was done.

2. Key evidence
   - <query / artefact> -> <result>
   
3. Actions and their current state
   <action> | <time> | still in place? | owner if handed off

4. Timeline (UTC)
   first malicious or triggering event: <time>
   alert created:                       <time>
   first analyst action:                <time>
   containment (if TP):                 <time>
   closed:                              <time>

5. Root cause and follow-ups
   Root cause (if known): <...>
   Follow-up tickets: <id | team | what>

6. Detection feedback
   Rule behaved: <as intended | fired late | noisy | missed related activity>
   Tuning ticket: <id or n/a>

7. User / owner notification
   <who was told what, when, and how>
```

## Worked example

```text
Case ID:          SOC-2026-11884
Closed by:        soc-l2-05         Closed (UTC): 2026-12-03 11:20
Verdict:          True positive
Classification:   Illicit consent grant (blocked before data access)
ATT&CK:           T1528

1. Summary
   user2@contoso.example consented to "PDF Toolkit Pro", a multi-tenant app published by an
   unverified publisher, granting Mail.Read and offline_access. Graph activity logs showed
   no calls by the app's service principal before the grant was removed. The grant was
   removed, the service principal disabled and user consent for unverified publishers turned off by the IAM team.

2. Key evidence
   - AuditLogs "Consent to application" 2026-12-02 17:41 by user2 -> scopes Mail.Read offline_access
   - MicrosoftGraphActivityLogs for the app id, 17:41 to 10:05 -> 0 requests
   - Get-MgOauth2PermissionGrant for the client service principal -> 1 grant (user2 only)

3. Actions
   Remove-MgOauth2PermissionGrant | 10:12 | removed | n/a
   Service principal disabled      | 10:15 | yes      | IAM team (IAM-2290) decides deletion
   User consent setting change     | 10:50 | yes      | IAM team (IAM-2291)

4. Timeline
   first event 2026-12-02 17:41 | alert 2026-12-02 17:58 | first action 2026-12-03 08:31
   containment 2026-12-03 10:12 | closed 2026-12-03 11:20

5. Root cause and follow-ups
   Root cause: user consent allowed for any app requesting low-impact plus Mail.Read.
   Follow-ups: IAM-2291 (consent policy), SOC-QA-118 (alert waited 14 h, medium SLA is 8 h)

6. Detection feedback
   Rule behaved as intended. Severity raised to high for consents including Mail.* scopes: DE-4415.

7. Notification
   user2 told by phone 10:20 and by email 10:25; manager copied.
```

## Done when

- [ ] Verdict is one of the four values and matches the evidence listed
- [ ] Every action shows whether it is still in place and who owns it now
- [ ] All five timeline points are filled (or marked n/a with reason) so MTTD, MTTA and MTTR can be computed
- [ ] Follow-up tickets exist and are linked
- [ ] Detection feedback is filled for every verdict, not only false positives
- [ ] User or asset owner notification is recorded
