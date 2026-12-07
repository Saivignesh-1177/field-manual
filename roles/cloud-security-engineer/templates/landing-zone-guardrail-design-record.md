---
template: landing-zone-guardrail-design-record
owner: <cloud-security-team>
version: 1.1
review_date: <yyyy-mm-dd>
---

# Landing-zone guardrail design record

Decision record for one preventive or detective guardrail (Azure Policy, SCP, RCP, declarative policy, Config rule, Entra setting) from intent to rollout.
Use when: adding, changing or retiring a guardrail at management group, OU or tenant scope.

> One record per guardrail. Keep it next to the policy code (`guardrails/<id>/README.md`). The record is the design evidence auditors ask for, so write the "why" as if the reader was not in the meeting.

## 1. Identity of the guardrail
| Field | Value |
|---|---|
| ID | GR-<nnn> |
| Name | <short, verb-first name> |
| Status | Proposed / Audit / Enforced / Retired |
| Cloud and mechanism | <Azure Policy deny / SCP / RCP / EC2 declarative policy / Config rule / Entra CA> |
| Scope | <MG / OU / tenant id>, exclusions: <list> |
| Control mapping | <NIST 800-53 IDs>, <MCSB / CIS / FSBP IDs>, <ATT&CK technique mitigated> |
| Author / approver | <role> / <role> |

## 2. Problem
> What goes wrong without this guardrail. Quote the finding counts or incident that triggered it.

## 3. Options considered
| Option | Prevents | Breaks | Cost / effort | Chosen |
|---|---|---|---|---|
| | | | | |

## 4. Design
> Paste the policy rule or SCP statement. Explain each condition. Name the exemption mechanism (Azure policy exemption with expiry, SCP condition on a tagged role).

## 5. Blast radius and testing
| Question | Answer |
|---|---|
| Resources currently non-compliant | <count, from audit mode or query> |
| Deploy pipelines that will fail | <list> |
| Test environment and result | <sandbox MG / OU, test cases run> |
| Break-glass path | <role or exemption that bypasses it> |

## 6. Rollout
Notice and monitoring periods are a suggested default, tune to your environment.

| Step | Date | Done |
|---|---|---|
| Audit / detective mode in all scopes | | |
| Notice to engineering (2 weeks) | | |
| Enforce in non-prod | | |
| Enforce in prod | | |
| Monitor denies for 14 days | | |

## 7. Rollback
> Exact action to revert (unassign policy, detach SCP) and who can do it.

## 8. Monitoring
> Which log shows denies (Activity log `Microsoft.Authorization/policies/deny/action`, CloudTrail `errorCode=AccessDenied` with SCP context) and which dashboard tracks them.

## Worked example (fictional)

| Field | Value |
|---|---|
| ID | GR-017 |
| Name | Deny disabling of CloudTrail and GuardDuty in member accounts |
| Status | Enforced |
| Mechanism | SCP attached to root OU, excludes management account (SCPs do not apply there anyway) |
| Control mapping | NIST AU-9, SI-4; FSBP CloudTrail.1, GuardDuty.1; ATT&CK T1562.008 |

Problem: 2026-Q2 tabletop showed a compromised admin role in a member account could stop the org trail delivery for that account's events and delete the GuardDuty detector with no preventive control. Security Hub showed 0 current violations, so impact on teams is low.

Options:
| Option | Prevents | Breaks | Chosen |
|---|---|---|---|
| Detective alert only | Nothing | Nothing | No, alert arrives after logs stop |
| SCP deny with exception for security admin role | Tampering by any member role | Nothing known | Yes |
| Permissions boundary on every role | Same | Every role must carry boundary | No, too much toil |

Design:
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "DenyLogTamper",
    "Effect": "Deny",
    "Action": [
      "cloudtrail:StopLogging", "cloudtrail:DeleteTrail", "cloudtrail:UpdateTrail", "cloudtrail:PutEventSelectors",
      "guardduty:DeleteDetector", "guardduty:UpdateDetector", "guardduty:DisassociateFromMasterAccount", "guardduty:DisassociateFromAdministratorAccount"
    ],
    "Resource": "*",
    "Condition": {
      "ArnNotLike": { "aws:PrincipalArn": "arn:aws:iam::*:role/<security-admin-role>" }
    }
  }]
}
```
Blast radius: 0 non-compliant resources; Terraform module `guardduty-member` calls `UpdateDetector` to set finding frequency, so that pipeline runs as the security admin role. Tested in `ou-sandbox`: 6 denied API calls confirmed, 1 allowed for exempt role.

Rollout: audit by CloudTrail query 2026-06-01, notice 2026-06-03, enforce sandbox 2026-06-10, prod 2026-06-17. Rollback: `aws organizations detach-policy --policy-id <p-id> --target-id <ou-id>` by org admin. Monitoring: Sentinel rule on `AWSCloudTrail | where ErrorCode == "AccessDenied" and EventName in (...)`.

## Done when
- [ ] Problem stated with data
- [ ] At least two options compared
- [ ] Policy code in repo and reviewed by 2 people
- [ ] Tested in sandbox scope with recorded results
- [ ] Exemption and rollback paths documented and tested
- [ ] Monitoring query or rule exists and has fired in test
- [ ] Control mapping updated in the framework mapping sheet
