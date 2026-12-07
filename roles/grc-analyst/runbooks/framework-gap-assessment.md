# Runbook: New Framework Gap Assessment

Purpose: measure how far the current control set is from a framework you have not been audited against yet, and produce a costed, dated plan to close the gap.
Use when: leadership or a customer asks for a new certification or attestation (for example adding ISO 27001 to an existing SOC 2, adding PCI DSS for a new payments product, becoming a HIPAA business associate, or a framework version change such as PCI DSS 3.2.1 to 4.0.1).

## Trigger

- Sales or contract requirement with a date, or
- Board or regulator request, or
- Framework revision affecting a current certification.

## Preconditions

- [ ] Business reason and target date written down (who asked, why, by when).
- [ ] Official copy of the framework obtained from the source (purchased ISO standard, PCI document library, eCFR for HIPAA, NIST CSRC). Do not work from summaries.
- [ ] Current control library and [crosswalk](../templates/control-crosswalk.md).
- [ ] An exec sponsor who can fund remediation.

## Steps

1. **Define scope.** Which entities, products, systems, data and locations will the new framework cover? Draw the boundary on the architecture and data-flow diagrams. For PCI, find every system that stores, processes or transmits cardholder data, plus connected and security-impacting systems. For HIPAA, find every system touching ePHI. Write the scope down and get the sponsor to sign it; scope drives cost more than anything else.

2. **Build the requirement list.** One row per requirement ID from the official source, with your own one-line summary (do not paste framework text into shared tools if the licence forbids it, for example ISO).

3. **Map existing controls.** For each requirement, find matching internal controls using the crosswalk. Rate each:

   | Rating | Meaning | Score |
   |---|---|---|
   | Met | Control exists, covers the scope, tested effective in the last 12 months | 3 |
   | Partial: evidence gap | Control operates but there is no evidence that meets this framework's expectation | 2 |
   | Partial: design gap | Control exists but misses a parameter (frequency, scope, strength) | 1 |
   | Not met | No control | 0 |
   | Not applicable | Requirement does not apply to scope; justification recorded | excluded |

4. **Verify a sample, do not trust self-reporting.** For every requirement rated Met, check one piece of current evidence. Pull it yourself where possible:
   ```bash
   aws configservice describe-compliance-by-config-rule --compliance-types NON_COMPLIANT --output table
   az policy state summarize --subscription <subscription-id>
   gh api repos/<org>/<repo>/rulesets
   ```
   ```powershell
   Get-MgIdentityConditionalAccessPolicy | Select-Object DisplayName,State
   ```
   AWS Security Hub and Microsoft Defender for Cloud both offer built-in standards (for example PCI DSS, NIST 800-53, CIS) that give a fast technical baseline. Treat them as an input, not as the assessment: they cover only cloud configuration, not process controls.
   ```bash
   aws securityhub get-enabled-standards
   az security regulatory-compliance-standards list --output table
   ```

5. **Score and summarise.** Coverage = sum of scores / (3 x applicable requirements). Report per framework domain, not only overall.

6. **Size each gap.** For each Partial or Not met item: what has to change (policy, process, tool, configuration), owner, effort (S under 5 days, M 5-20 days, L over 20 days), cost, dependency, and whether it must be operating before an audit period can start.

7. **Sequence the plan.** Order: scope reductions first (they shrink everything else: for PCI, tokenisation or outsourcing payment pages can remove whole systems), then items that must run for a full period before audit (logging, access reviews, vulnerability scans), then documentation.

8. **Decide the audit timeline.** Type I or stage 1 can happen once design is in place. Type II, ISO stage 2 and PCI assessments need controls operating for a period (SOC 2 Type II commonly 3-12 months; ISO needs at least one internal audit and management review cycle before stage 2). Work back from the target date.

9. **Present.** One page to the sponsor using [../../../shared/executive-risk-brief.md](../../../shared/executive-risk-brief.md): coverage by domain, top 5 gaps, cost, timeline, decisions needed (scope, budget, headcount, target date).

10. **Load the plan into the POA&M** ([template](../templates/poam.md)), tagged with the framework, and add the new framework column to the crosswalk.

## Verification

- Every requirement in the official source has exactly one row and a rating.
- Every Met rating has one verified evidence item.
- Every gap has owner, size, and date.
- Sponsor signed scope and decisions.

## Rollback

If scope turns out wrong mid-assessment (for example a newly found data flow puts more systems in PCI scope), stop, update the scope document, get it re-signed, and re-rate only the affected requirements. Record the change in a [decision record](../../../shared/decision-record.md).

## Evidence to keep

- Signed scope and diagrams.
- Requirement list with ratings and evidence references.
- Gap plan with costs and the sponsor decision.
- Crosswalk version updated.

## Worked example

> Fictional. Example Payments Ltd holds SOC 2 Type II and is asked by a European bank customer to get ISO/IEC 27001:2022 certification within 12 months. Assessment run 2026-10.

**Scope:** same system boundary as SOC 2 (payments platform, corporate IT supporting it, two offices).

**Coverage by Annex A theme (93 controls; 2 marked N/A with justification, leaving 91 rated, max score 273):**

| Theme | Controls | Met | Partial evidence | Partial design | Not met | N/A | Coverage |
|---|---|---|---|---|---|---|---|
| 5 Organisational | 37 | 26 | 6 | 3 | 2 | 0 | 84% |
| 6 People | 8 | 6 | 1 | 1 | 0 | 0 | 88% |
| 7 Physical | 14 | 7 | 3 | 2 | 0 | 2 | 81% |
| 8 Technological | 34 | 27 | 4 | 2 | 1 | 0 | 89% |
| **Total** | **93** | **66** | **14** | **8** | **3** | **2** | **86%** |

Coverage = (66x3 + 14x2 + 8x1 + 3x0) / (3 x 91) = 234 / 273 = 86%.

**Gaps that are not about Annex A (the ISO management system clauses 4-10 that SOC 2 does not require):**

| Gap | Clause | Size | Owner |
|---|---|---|---|
| ISMS scope statement and context analysis | 4.1-4.3 | S | GRC Lead |
| Statement of Applicability | 6.1.3 | M | GRC Analyst |
| Information security objectives with measurement | 6.2 | S | CISO |
| Internal audit programme by independent auditor | 9.2 | M | GRC Lead (external contractor) |
| Management review with required inputs | 9.3 | S | CISO |

**Top Annex A gaps:** 5.7 threat intelligence (not met: no documented process), 5.23 cloud services policy (not met), 8.12 data leakage prevention (not met for email), 7.4 physical security monitoring at the smaller office (partial design), 5.30 ICT readiness for continuity (partial design: no DR test for the corporate stack).

**Timeline:** gaps closed by 2027-03; internal audit 2027-04; management review 2027-05; stage 1 2027-06; stage 2 2027-08. Decision requested: budget for internal audit contractor and email DLP licence.

## Done when

- [ ] Scope signed by the sponsor.
- [ ] Every requirement rated, with N/A justified.
- [ ] Met ratings spot-verified with real evidence.
- [ ] Gaps sized, owned, dated and loaded into the POA&M.
- [ ] Timeline accounts for operating periods and certification body lead times.
- [ ] Sponsor decisions recorded.
