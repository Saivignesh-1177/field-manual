---
template: policy
owner: <policy owner role>
version: <major.minor>
approved_by: <approver role>
approved_on: <YYYY-MM-DD>
effective_from: <YYYY-MM-DD>
next_review: <YYYY-MM-DD, max 12 months after approval>
classification: Internal
---

# <Policy Name> Policy

Purpose: state, in testable sentences, what the organisation requires for <topic>, who must comply, and who checks.
Use when: writing a new security policy or rewriting an old one. Every "must" in a policy is something an auditor will test, so write only what you can prove.

> House rules for policy writing:
> - Policy says **what** and **who**. Standards say **which settings**. Procedures say **how**. Keep them in separate documents and link them; policy changes need approval, standards and procedures can change faster.
> - Use "must" for requirements, "should" for recommendations. Avoid "shall", "endeavour", "where possible".
> - Each requirement gets a number so evidence and exceptions can cite it.
> - Every number in a requirement (days, hours, percentages) must be measurable today. If you cannot measure it, do not commit to it yet.
> - Keep it under 4 pages. Long policies are not read.

## 1. Purpose

> One or two sentences. What risk does this policy reduce?

## 2. Scope

> Systems, data, people (employees, contractors, vendors) and locations covered. State what is out of scope.

## 3. Roles

| Role | Responsibility under this policy |
|---|---|
| Policy owner | Maintains this policy, answers questions, reviews annually |
| <role> | |

## 4. Requirements

| ID | Requirement | Standard / procedure | Evidence that proves it |
|---|---|---|---|
| <ABC>-1 | | | |

## 5. Exceptions

Exceptions follow the [security exception process](../../../shared/security-exception.md). Maximum length 12 months. No exception is valid without a compensating control and an approver at the level set in the exception process.

## 6. Enforcement

> State consequences in proportion. Reference the HR disciplinary process rather than restating it.

## 7. Related documents and mappings

| Reference | IDs |
|---|---|
| Framework mapping | |
| Standards | |
| Procedures | |

## 8. Revision history

| Version | Date | Change | Approved by (role) |
|---|---|---|---|

## Worked example

> Fictional. Example Payments Ltd.

---
policy: Access Control Policy | owner: Head of Identity | version 3.1 | approved by CISO on 2026-11-15 | next review 2027-11-15

**1. Purpose.** Limit access to company systems and data to people and services that need it, for as long as they need it, so that a compromised account causes the least possible damage.

**2. Scope.** All production systems, corporate SaaS applications, cloud accounts and source code repositories. Applies to employees, contractors, and vendor staff with accounts. Out of scope: public marketing website content editing (covered by the Web Publishing Standard).

**3. Roles.**

| Role | Responsibility |
|---|---|
| Head of Identity (policy owner) | Owns this policy and the Identity Standard. |
| System owner | Approves access to their system, performs quarterly reviews. |
| Line manager | Requests access for direct reports, confirms role changes within 2 business days. |
| IAM Engineering | Provisions and removes access, runs the identity provider. |
| GRC | Tests compliance, runs the access review schedule. |

**4. Requirements.**

Timings in these example requirements (hours, days) are suggested defaults, tune to your environment.

| ID | Requirement | Standard / procedure | Evidence |
|---|---|---|---|
| AC-1 | Every person must have a unique account. Shared human accounts are not permitted. | Identity Standard s2 | IdP user export; credential report |
| AC-2 | Access must be approved by the system owner before it is granted, except birthright access defined by role in the role catalogue. | Access Request Procedure | Access request tickets |
| AC-3 | Access to all corporate and production systems must require phishing-resistant MFA or MFA via the company authenticator app. | Conditional Access Standard | CA policy export, MFA registration report |
| AC-4 | Administrative access to production must be time-limited (just-in-time) with a maximum session of 8 hours, except for 2 break-glass accounts. | Privileged Access Standard | PIM activation log |
| AC-5 | Accounts of people who leave must be disabled within 4 hours of the termination time recorded in HRIS. | Leaver Procedure | HRIS termination report vs IdP audit log |
| AC-6 | System owners must review all access to their in-scope systems every quarter and record keep/remove decisions. Removals must complete within 5 business days of the review. | Access Review Runbook | Review tickets |
| AC-7 | Accounts with no sign-in for 90 days must be disabled. | Stale Account Procedure | Monthly dormant account report |
| AC-8 | Service accounts and workload identities must have a named owner and must not be used for interactive sign-in. | Service Identity Standard | Service identity inventory |

**7. Mapping.** NIST SP 800-53 AC-2, AC-6, IA-2, PS-4; ISO/IEC 27001:2022 5.15, 5.16, 5.18, 8.2, 8.5; SOC 2 CC6.1, CC6.2, CC6.3; HIPAA 164.308(a)(3)(ii)(C), 164.308(a)(4)(ii)(C), 164.312(a)(2)(i), 164.312(d); PCI DSS 7.2, 8.2, 8.2.6, 8.4.

---

## Done when

- [ ] Every requirement has an ID, an owner via the roles table, and named evidence.
- [ ] Every number in a requirement is already measured somewhere.
- [ ] Policy is under 4 pages; settings moved to standards.
- [ ] Mapping to frameworks completed from the [crosswalk](control-crosswalk.md).
- [ ] Approved by the role named in the policy governance standard, with date recorded.
- [ ] Published where all in-scope people can read it; acknowledgement tracked if required.
- [ ] Next review date is within 12 months (ISO 5.1 and PCI 12.1.2 require periodic review).
