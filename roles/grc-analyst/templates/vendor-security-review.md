---
template: vendor-security-review
owner: <GRC lead role>
version: 1.0
last_reviewed: <YYYY-MM-DD>
next_review: <YYYY-MM-DD>
classification: Internal
---

# Vendor Security Questionnaire and Review

Purpose: decide, with proportionate effort, whether a vendor can be trusted with the access and data it will get, and on what conditions.
Use when: onboarding a new vendor, renewing a contract, a vendor has a breach, or a vendor's scope changes (new data type, new integration, AI features added). Supports NIST SP 800-53 SA-9 and SR-6, ISO/IEC 27001:2022 5.19-5.22 and 5.23 (cloud), SOC 2 CC9.2, PCI DSS 12.8, HIPAA 164.308(b)(1).

> Tier first, then ask only the questions the tier needs. Do not send a 300-question spreadsheet to a vendor that gets a mailing list. If the vendor has a current SOC 2 Type II or ISO 27001 certificate with relevant scope, read that before sending questions and only ask what it does not cover.

## 1. Intake and tiering

| Question | Answer |
|---|---|
| Vendor and service | |
| Business owner (role) | |
| Data the vendor will store, process or access | None / Internal / Confidential / Regulated (PHI, PAN, personal data) |
| Access into our environment | None / SSO user access only / API integration / Network or privileged access |
| Criticality if unavailable | Low / Medium (workaround exists) / High (core service stops) |
| Uses AI on our data | Yes / No |
| Annual spend | |

Re-review intervals are suggested defaults, tune to your environment.

| Tier | Rule (highest that applies) | Review depth | Re-review |
|---|---|---|---|
| Critical | Regulated data, privileged or network access, or core service | Full questionnaire, report review, architecture call, contract clauses | 12 months |
| High | Confidential data or API integration with write access | Report review plus targeted questions | 12 months |
| Medium | Internal data, SSO user access | Short questionnaire or report review | 24 months |
| Low | No data, no access | Intake only | At renewal |

## 2. Questionnaire (Critical and High tiers)

> Ask for evidence, not yes/no. Each question lists what a good answer contains.

| # | Area | Question | Good answer includes |
|---|---|---|---|
| Q1 | Assurance | Provide your most recent independent assurance reports and certificates. | SOC 2 Type II within 12 months, or ISO 27001 certificate plus Statement of Applicability, scope covering the service we buy; PCI AOC if handling PAN |
| Q2 | Assurance | List subservice providers (hosting, support, AI model providers) that handle our data. | Named providers, regions, and how they are assessed |
| Q3 | Identity | How do your staff authenticate to systems holding customer data? | SSO with MFA for all staff; phishing-resistant MFA for admins |
| Q4 | Identity | Do you support SSO (SAML/OIDC) and SCIM for our users? | Yes, at the tier we are buying |
| Q5 | Identity | How often is staff access to customer data reviewed and how fast is leaver access removed? | Quarterly review, removal within 1 business day |
| Q6 | Data | Where is our data stored and processed (regions)? | Named regions, contractual commitment |
| Q7 | Data | How is data encrypted at rest and in transit, and who manages keys? | Strong encryption at rest, TLS 1.2+ in transit, key management service with access logging; customer-managed keys if needed |
| Q8 | Data | How is our data deleted at contract end and how is that confirmed? | Deletion within a stated number of days, written confirmation |
| Q9 | Workload | What is your patching SLA for critical vulnerabilities? | Defined SLA (for example 14-30 days), measured |
| Q10 | Delivery | How are code changes reviewed and deployed to production? | Peer review, automated tests, restricted deploy rights |
| Q11 | Delivery | When was your last external penetration test, and were high findings fixed? | Within 12 months, summary letter, remediation status |
| Q12 | Detection & Response | How quickly will you notify us of a security incident affecting our data? | Contractual commitment, typically 24-72 hours, named contact route |
| Q13 | Detection & Response | Do you log access to customer data, and can we get those logs on request? | Yes, retention 12 months or more |
| Q14 | Network | Is the production environment segmented from corporate networks? | Yes, with description |
| Q15 | Availability | What are your RTO and RPO, and when was DR last tested? | Stated targets, test within 12 months |
| Q16 | Governance | Do employees with data access have background checks and annual security training? | Yes, per local law |
| Q17 | AI Systems | Do you use our data to train or fine-tune models, including models of your subprocessors? | No, contractually, or opt-out confirmed in writing |
| Q18 | AI Systems | Which AI model providers receive our data, where, and with what retention? | Named providers, region, zero or short retention, listed as subprocessors |
| Q19 | Privacy | Will you sign our DPA (and a BAA if PHI is involved)? | Yes |

## 3. Review record

| Field | Value |
|---|---|
| Reviewer (role) | |
| Evidence reviewed | Report names, periods, dates |
| SOC 2 report: opinion type, exceptions, CUECs relevant to us | |
| Gaps found | |
| Risk rating | Low / Medium / High / Critical (use [risk-register.md](risk-register.md) scales) |
| Decision | Approve / Approve with conditions / Reject |
| Conditions | |
| Contract clauses required | Breach notice time, right to audit, data deletion, subprocessors, AI training restriction |
| Complementary user entity controls we must run | |
| Re-review date | |

> CUECs (complementary user entity controls) are the controls the vendor's auditor assumes **you** run, such as reviewing your own users in the vendor's tool. Copy each relevant one into your control library; otherwise the vendor's report does not cover you.

## Worked example

> Fictional. Vendor "TicketDesk Cloud" (support ticketing SaaS) for Example Payments Ltd.

**Intake:** Confidential and personal data (customer names, emails, ticket text that sometimes includes partial card numbers); API integration with write access to the CRM; High criticality; vendor added an AI reply-drafting feature in 2026. **Tier: Critical** (personal data plus write integration plus core service).

**Evidence reviewed:** SOC 2 Type II, period 2025-10-01 to 2026-09-30, unqualified opinion, Security and Confidentiality criteria; one exception in their access review control (1 of 4 quarters late). Penetration test summary letter dated 2026-06. Subprocessor list.

**Gaps found:**
1. Q17/Q18: AI drafting feature sends ticket text to a third-party model provider in a region not listed in our DPA. Training opt-out exists but is off by default.
2. Q12: contract says incident notification "without undue delay", no hours.
3. Partial card numbers in ticket text: vendor is not PCI assessed. Our own process allows agents to paste card data.

**CUECs relevant to us:** customer reviews its own users quarterly; customer enables SSO enforcement; customer configures data retention.

**Risk rating:** High (L3 x I4 = 12) before conditions, Medium (L2 x I3 = 6) after.

**Decision:** Approve with conditions.

| Condition | Owner | Due |
|---|---|---|
| Disable AI drafting or confirm training opt-out and add the model provider region to DPA | VP Customer Support | Before go-live |
| Contract amendment: incident notification within 48 hours | Legal | Before signature |
| Enable SSO enforcement and SCIM; add TicketDesk to quarterly access review | IAM Engineer, GRC | Before go-live |
| Enable vendor's card-number redaction feature; add agent guidance not to paste card data | Support Ops | Before go-live |
| Re-review | GRC | 2027-12 |

Risk register entry R-2026-022 updated; POA&M items POA-2026-085 to 088 raised for conditions.

## Done when

- [ ] Tier assigned from intake answers, not from spend alone.
- [ ] Independent assurance report read, including exceptions, scope and CUECs, not only the cover page.
- [ ] Every gap has a condition, a risk rating, or an explicit acceptance.
- [ ] AI and subprocessor data flows confirmed in writing.
- [ ] Contract clauses requested via Legal and confirmed in the signed version.
- [ ] CUECs added to the internal control library.
- [ ] Vendor inventory updated with tier, decision and re-review date.
