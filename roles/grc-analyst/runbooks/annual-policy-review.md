# Runbook: Annual Policy Review

Purpose: review, update, approve and republish every security policy within 12 months of its last approval, with a record an auditor can follow.
Use when: a policy's next review date is within 60 days, a framework version changes, a major incident or reorganisation happens, or an audit flags a policy gap. Supports ISO/IEC 27001:2022 5.1, SOC 2 CC5.3, NIST -1 controls, HIPAA 164.316(b)(2)(iii), PCI DSS 12.1.2.

## Trigger

- Policy register shows next review date within 60 days, or
- Event-driven: new regulation, framework update, incident postmortem action, new business line.

## Preconditions

- [ ] Policy register exists listing every policy, owner role, approver role, version, approval date, next review date.
- [ ] Current approved versions are locked (read-only, versioned repository or document system).
- [ ] Inputs gathered for the year: audit findings, exceptions granted against each policy, incidents, risk register changes, framework changes, organisation changes.

## Steps

1. **Plan the cycle (T-60 days).** Group policies into batches of 3-5 so approvers are not sent 20 documents at once. Book approval slots in the governance meeting calendar.

2. **Collect evidence of how each policy worked this year.** For each policy, fill this table:

   | Input | Question | Source |
   |---|---|---|
   | Exceptions | How many exceptions were granted against each requirement? Many exceptions to one requirement means the requirement is wrong or the tooling is missing. | Exception register |
   | Findings | Did any audit or internal test fail on this policy? | POA&M |
   | Incidents | Did an incident show the policy was missing something? | Postmortems |
   | Metrics | Are the numbers in the policy (days, hours, percentages) being met? | Metrics pack |
   | Frameworks | Did any mapped framework change? | Crosswalk |
   | Organisation | New systems, teams, regions, AI tools? | Change log, asset inventory |

3. **Draft changes in a branch or tracked-change copy.** Use [../templates/policy-template.md](../templates/policy-template.md). Rules:
   - Move settings and tool names out of the policy into standards.
   - Remove requirements nobody can measure; add them back once measurable.
   - Every new or changed requirement keeps or gets an ID.
   - If you keep the policy in git, review via pull request:
     ```bash
     git switch -c policy-review-2027
     # edit files
     gh pr create --title "Annual review: Access Control Policy v3.2" --body "Changes: AC-5 removal SLA 24h to 4h; AC-9 added for AI service accounts. Inputs: 3 exceptions, finding POA-2026-066."
     ```

4. **Consult.** Send the draft to the owners of affected controls (Identity, Cloud, SOC, DevOps), Legal and Privacy, and HR for anything that touches staff conduct. Allow 10 business days (suggested default, tune to your environment). Record each comment and how it was handled.

5. **Impact check.** For each changed requirement, answer: does this create a new control, change a test procedure, or invalidate an existing exception? Update the control library and the [crosswalk](../templates/control-crosswalk.md) in the same change.

6. **Approve.** Present to the approver role (normally CISO, and an executive committee for the top-level information security policy). Record approval with date in a system that timestamps it (ticket, e-signature, meeting minutes with attendance).

7. **Publish.** Replace the old version in the policy library, keep the old version archived. Update front-matter: version, approved_on, effective_from, next_review.
   ```bash
   gh pr merge <pr-number> --squash   # if policies are in git; merge only after the approval record exists
   gh release create policies-2027-01 --notes "Annual policy review: 5 policies approved 2027-01-20"
   ```

8. **Communicate.** Send a short change summary to affected staff (what changed, what they must do differently, by when). If acknowledgement is required, launch it through the LMS or HR system and track completion.

9. **Update the register.** New version, approval date, next review date (maximum 12 months).

## Verification

- Policy register: 100% of policies have approval date within the last 12 months.
- Every changed requirement is reflected in the control library and test procedures.
- Acknowledgement completion at or above the target (for example 95% within 30 days).

## Rollback

If a published policy contains an error that creates an impossible requirement: publish a minor version correcting it, approved by the same approver role, with the error noted in the revision history. Do not silently edit an approved version.

## Evidence to keep

- Policy register snapshot after the cycle.
- Each policy's tracked-change draft or pull request with review comments.
- Consultation log.
- Approval records with dates.
- Published versions and archived prior versions.
- Communication sent and acknowledgement completion report.

## Worked example

> Fictional. Access Control Policy v3.1 to v3.2, January 2027.

| Input | Finding | Change |
|---|---|---|
| Exceptions | 0 against AC-3 (MFA) | No change |
| Findings | POA-2026-066: contractor leavers removed late | AC-5 now explicitly covers contractors and requires end date at request time |
| Incidents | INC-2026-031: AI coding agent token with broad repo write access | New AC-9: AI agents and automation identities follow the Service Identity Standard with scoped, expiring tokens |
| Metrics | Leaver removal median 1.2h, 98th percentile 3.5h | Keep 4h target |
| Frameworks | None changed | n/a |

Approved by CISO on 2027-01-20; published 2027-01-21; acknowledgement 97% at day 30.
