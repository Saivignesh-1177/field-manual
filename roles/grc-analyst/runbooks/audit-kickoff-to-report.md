# Runbook: External Audit, Kickoff to Report

Purpose: run an external audit (SOC 2, ISO 27001, PCI DSS, HIPAA evaluation, customer audit) from scoping to final report with no surprises.
Use when: an audit engagement letter is signed or an audit date is set. Start no later than 90 days before fieldwork.

## Trigger

- Audit calendar date reached T-90, or
- Customer or regulator requests an audit, or
- New certification target agreed by leadership.

## Preconditions

- [ ] Engagement letter or statement of work signed, with scope, period and fees.
- [ ] Exec sponsor named (role).
- [ ] Control library and [crosswalk](../templates/control-crosswalk.md) current.
- [ ] Prior year report, findings and management responses available.
- [ ] Evidence portal access set up for GRC; auditor accounts restricted to the portal only.
- [ ] Read-only audit roles exist in cloud and identity systems for evidence pulls.

## Steps

### Phase 1: Scope and plan (T-90 to T-60)

1. Confirm scope in writing with the auditor: entities, systems, locations, trust services criteria or Annex A applicability, period dates, carve-outs (subservice organisations such as cloud providers).
2. For ISO, update the Statement of Applicability. For PCI, confirm the scope document and CDE diagram (PCI 12.5.2). For SOC 2, confirm the system description boundaries.
3. Freeze the control list. Create the [audit readiness tracker](../templates/audit-readiness-tracker.md) and set every control to a starting RAG status.
4. Agree sample sizes and evidence formats with the auditor. Record in the kickoff minutes.
5. Collect subservice organisation reports (cloud provider SOC 2 reports via their compliance portals) and record CUECs you must operate.
   ```bash
   aws artifact list-reports --query 'reports[].[id,name,category,periodEnd]' --output table   # AWS Artifact report catalogue (needs artifact:ListReports)
   aws artifact get-report-metadata --report-id <report-id>
   ```
   > Downloading a report (`aws artifact get-term-for-report`, then `aws artifact get-report`) requires accepting the report's terms; the AWS Artifact console is simpler for a one-off download. For Azure, use the Service Trust Portal.

### Phase 2: Readiness (T-60 to T-14)

6. Pull populations for the period so far and save them with hashes (see [../cheatsheet.md](../cheatsheet.md) "Evidence integrity").
   ```bash
   d=evidence/$(date +%F); mkdir -p $d/IAM
   aws iam generate-credential-report && sleep 10
   aws iam get-credential-report --query Content --output text | base64 -d > $d/IAM/cred-report.csv
   sha256sum $d/IAM/* >> $d/SHA256SUMS
   ```
7. Dry-run test the four highest-risk control areas with [control-test-procedure.md](../templates/control-test-procedure.md): access provisioning and removal, access reviews, change management, vulnerability remediation.
8. Raise every failure as a POA&M item. For anything that cannot be fixed inside the period, draft a management response now: what happened, root cause, impact, remediation and date.
9. Pre-load the evidence request list ([template](../templates/evidence-request-list.md)) to the portal. Assign providers.
10. Brief control owners (30 minutes each): what will be asked, answer only the question, say "I will confirm and come back" when unsure, never guess, never volunteer unrelated issues, route new requests through GRC.

### Phase 3: Fieldwork (T-0 to end of fieldwork)

11. Hold a daily 15-minute stand-up with the auditor: open requests, re-requests, potential exceptions.
12. Track every request in the ERL with status. Target: 2 business days turnaround per request (suggested default, tune to your environment).
13. When the auditor flags a potential exception, the same day:
    1. Confirm the facts with the control owner.
    2. Check for mitigating evidence (compensating control, the item was out of scope, the sample was misread).
    3. If it is a real exception, open or update a POA&M item and update the management response draft.
14. Keep a log of every walkthrough: date, attendees (roles), systems shown, follow-ups.

### Phase 4: Report (end of fieldwork to final)

15. Receive the draft report. Review for factual accuracy only: system description, control wording, exception descriptions, dates. Return comments in writing within the agreed window.
16. Finalise management responses with control owners and the exec sponsor. Each response states: acknowledged, root cause, remediation done or planned, date.
17. Obtain the management representation letter signed by the right executive (the auditor supplies the form).
18. Receive the final report. Log every exception into the POA&M with severity High unless agreed otherwise.
19. Distribute the report under NDA rules: internal stakeholders, sales enablement (for customer requests), board pack summary.

### Phase 5: Close-out (within 30 days of final report)

20. Hold a retrospective: what took longest, which evidence was re-requested, which controls surprised you. Record three changes for next cycle.
21. Schedule continuous evidence collection for the next period (monthly pulls) so the next audit starts green.
22. Update the [crosswalk](../templates/control-crosswalk.md) and control library with any wording changes the auditor required.

## Verification

- All ERL items in status Accepted.
- Final report received; exception count matches POA&M items tagged to this audit.
- Every exception has a management response in the final report.
- Retrospective actions logged with owners.

## Rollback

Audits do not roll back. If scope was set wrong (system missed, wrong period), stop and agree a written scope change with the auditor before more fieldwork. If evidence submitted contained sensitive data in error, ask the auditor to delete it from the portal, get written confirmation, and log it as a data handling event with the privacy team.

## Evidence to keep (retain at least the longer of 7 years or your contractual requirement; HIPAA documentation needs 6 years under 164.316(b)(2)(i))

- Engagement letter, scope confirmation, kickoff minutes.
- Final ERL with hashes, all submitted files.
- Walkthrough log.
- Draft report comments, management responses, representation letter.
- Final report and bridge letters.
- Retrospective notes.
