---
title: New detection from threat intelligence
role: detection-engineer
type: runbook
version: 1.0
owner: <detection-engineering-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# New detection from threat intelligence

Turn a threat report, advisory, or incident finding into a tested production detection, or a documented decision not to build one.

Use when: a new report describes attacker behaviour relevant to your threat profile, CISA or a vendor publishes an advisory, or IR hands over a technique that was missed.

## Trigger

- Threat intel item accepted into the detection backlog with priority P1 (active against your sector or stack) or P2 (relevant, not yet seen).
- Post-incident action item: "no alert fired for <technique>".

## Preconditions

- Read access to SIEM/XDR and the raw log sources.
- Write access to the detection repo; CI runs query validation and tests.
- A lab or test tenant/account where you can safely produce the behaviour.
- Target turnaround: P1 within 2 business days to production, P2 within 10 (suggested default, tune to your environment).

## Steps

1. **Extract behaviours, not indicators.** From the report, list each attacker action as "actor does X using Y, which produces Z". Separate:
   - Indicators (IPs, domains, hashes): push to the TI platform or watchlist, set an expiry (30 to 90 days). Do not build a rule per IOC.
   - Behaviours: these become detections.
2. **Map each behaviour to ATT&CK.** Use the most specific sub-technique. Check the technique page on attack.mitre.org for the current ID; IDs get deprecated and revoked.
3. **Check existing coverage.** Search the repo and coverage map:
   ```bash
   grep -rl "T1098.001" detections/
   ```
   If a level 4 rule exists, run its positive test against the new variant. If it fires, record "covered" on the intel ticket and stop.
4. **Confirm telemetry.** For each behaviour, name the table and fields that would record it. Verify the data is there:
   ```kql
   // Example: does the field we need exist and populate?
   AuditLogs
   | where TimeGenerated > ago(7d)
   | where OperationName has "Certificates and secrets management"
   | take 10
   ```
   No data: open a log source onboarding record (template: ../templates/log-source-onboarding.md) and mark the coverage map level 0. Continue only for behaviours with telemetry.
5. **Reproduce in the lab.** Produce the behaviour in a test tenant/account and capture the raw events as the positive test fixture. Also capture one benign look-alike as the negative fixture. Examples:
   ```bash
   # AWS: new access key on a test user (T1098.001)
   aws iam create-access-key --user-name <test-user>
   ```
   ```powershell
   # Entra ID: add a secret to a test app registration (T1098.001), Microsoft.Graph module
   Connect-MgGraph -Scopes "Application.ReadWrite.All"
   Add-MgApplicationPassword -ApplicationId <test-app-object-id> -PasswordCredential @{ displayName = "de-test" }
   ```
   Clean up the test credential afterwards (step 11).
6. **Baseline before thresholds.** Run the draft logic over 30 days of production data without a threshold. Look at the distribution per entity:
   ```kql
   AuditLogs
   | where TimeGenerated > ago(30d)
   | where OperationName has "Certificates and secrets management"
   | summarize Events = count() by Actor = tostring(InitiatedBy.user.userPrincipalName), bin(TimeGenerated, 1d)
   | summarize Days = count(), P95 = percentile(Events, 95), Max = max(Events) by Actor
   | order by Days desc
   ```
   Decide: alert, alert with enrichment, or scheduled hunt (see cheatsheet "Decision quick reference").
7. **Write the spec.** Copy ../templates/detection-rule-spec.md. Fill FP analysis from the baseline and FN analysis from the report (what variants would evade).
8. **Write the rule and tests.** Rule in the repo format; fixtures under `tests/<rule-id>/`. Run locally or in CI:
   ```bash
   sigma check rules/            # if authoring in Sigma
   gh pr create --title "DET-<id>: <name>" --body "Spec, tests, intel ref <ticket>"
   ```
9. **Deploy in testing mode.** Enable the rule with alerts routed to a detection engineering queue (not the SOC) for 3 to 7 days, or replay 30 days of history. Record alert count and review every hit.
10. **Promote.** Route to SOC, confirm triage runbook link works, brief the SOC shift lead in the handover channel.
11. **Clean up lab artefacts.**
    ```bash
    aws iam list-access-keys --user-name <test-user>
    # ⚠️ deletes the test key; confirm the key ID from the list above first
    aws iam delete-access-key --user-name <test-user> --access-key-id <test-key-id>
    ```
12. **Update the coverage map** and close the intel ticket with links to spec, PR, and test evidence.

## Verification

- Positive fixture fires in CI and the live lab reproduction produced an alert in production within the expected latency.
- Negative fixture does not fire.
- Testing-mode alert volume is within the spec's expected range.
- Coverage map shows the technique at level 4 with today's test date.

## Rollback

- Disable the rule through the pipeline (revert PR), not by hand in the console, so repo and platform stay in sync.
- If the rule caused a flood, revert first, then file a tuning record and redeploy in testing mode.
- Coverage map goes back to the previous level with a note.

## Evidence to keep

- Intel source reference (report URL or ticket), with the date accessed.
- Spec, PR link, CI test results, lab reproduction commands and timestamps.
- Testing-mode alert review notes.
- Coverage map diff.

## Escalate when

- The behaviour is seen in your production data during baselining: stop rule work and hand to the SOC/IR as a potential incident (../../incident-responder/).
- Telemetry is missing for a P1 behaviour: escalate to the platform team lead and record the gap as a risk.
- The rule cannot be built without a licence or product you do not have: record in the coverage map gap list with cost and take it to the security leadership review.
