---
owner: <implementer-role>
version: 1.0
review_date: <yyyy-mm-dd>
change_id: <CHG-nnnnn>
type: <standard|normal|emergency>
risk: <low|medium|high>
status: <draft|approved|implemented|closed|rolled-back>
---

# Change request (security-relevant)

Records what will change, why, the risk, how it is tested, and how to undo it, so a reviewer can approve without a meeting.

Use when: a change touches production, identity (roles, policies, conditional access), network paths (firewall, security groups, routing, DNS), encryption or keys, logging pipelines, or CI/CD permissions. Supports NIST SP 800-53 CM-3, CM-4; ISO/IEC 27001:2022 Annex A 8.32; SOC 2 CC8.1.

> Change types
> | Type | Meaning | Approval |
> |---|---|---|
> | Standard | Pre-approved, repeatable, low risk, has a tested runbook | None per instance; log it |
> | Normal | Everything else | Peer review + change owner; CAB for high risk |
> | Emergency | Needed now to stop an incident or outage | One approver now, full review within 2 business days |
>
> Risk rating (thresholds are suggested defaults, tune to your environment): High if any of: affects authN/authZ for >100 users, removes a security control even briefly, changes internet exposure, cannot be rolled back in under 30 minutes, touches regulated data stores.

## 1. What and why
| Field | Value |
|---|---|
| Summary | |
| Reason / linked ticket | |
| Systems and environments | |
| Zones affected | |
| Window (UTC) | |
| Implementer role | |
| Approver roles | |

## 2. Security impact analysis
| Question | Answer |
|---|---|
| Does it change who or what can access something? | |
| Does it change internet exposure or network paths? | |
| Does it change logging, alerting, or retention? | |
| Does it change encryption or key use? | |
| Does it disable any control, even temporarily? For how long? | |
| Blast radius if it goes wrong | |
| Who must be told (SOC, service desk, customers)? | |

## 3. Pre-checks and plan
> Numbered steps with exact commands. Dry-run or plan output attached.

## 4. Verification
> How you prove it worked and nothing else broke. Include the expected output.

## 5. Rollback
> Trigger (when you will roll back), steps, time to roll back, and data loss if any.

## 6. Approval and record
| Role | Decision | Timestamp (UTC) |
|---|---|---|

## 7. Post-implementation
| Item | Value |
|---|---|
| Implemented at | |
| Result | success / partial / rolled back |
| Deviations from plan | |
| Evidence links | |

---

## Worked example

```
change_id: CHG-20731  type: normal  risk: high  status: closed
```

**1. What and why**
| Field | Value |
|---|---|
| Summary | Remove public ingress (0.0.0.0/0 on 443) from the admin portal load balancer security group; access via private endpoint and VPN only |
| Reason | Pen test finding PT-2026-07 (medium), risk R-061 |
| Systems | AWS account `<account-id>`, region eu-west-1, SG `<sg-id>` |
| Zones | Network, Identity |
| Window | 2026-09-16 19:00-20:00 UTC |
| Implementer | cloud-engineer |
| Approvers | Admin portal owner, cloud-security-engineer, CAB (high risk) |

**2. Impact analysis (excerpt)**
| Question | Answer |
|---|---|
| Access change? | Yes. 37 admin users must use VPN. All 37 confirmed VPN-enabled (report attached). |
| Exposure? | Reduces: portal no longer reachable from internet. |
| Logging? | No change. VPC flow logs already on. |
| Disables a control? | No. |
| Blast radius | Admin portal unreachable for admins if private path fails. Customer traffic unaffected (different LB). |
| Tell | Service desk (VPN tickets), SOC (expect drop in WAF hits on this host). |

**3. Plan**
1. Record current rules:
   `aws ec2 describe-security-group-rules --filters Name=group-id,Values=<sg-id> --output json > sg-before.json`
2. Confirm the private path works from VPN before removing public:
   `curl -sS -o /dev/null -w "%{http_code}\n" https://<admin-portal-private-dns>/healthz` expect `200`.
3. ⚠️ Remove the public rule. Find the rule ID in `sg-before.json`, then:
   `aws ec2 revoke-security-group-ingress --group-id <sg-id> --security-group-rule-ids <sgr-id>`
   (Dry-run first: add `--dry-run`; expect `DryRunOperation` error meaning it would succeed.)

**4. Verification**
- `aws ec2 describe-security-group-rules --filters Name=group-id,Values=<sg-id>` shows no `0.0.0.0/0` or `::/0` on 443.
- From outside VPN, `curl -m 5 https://<admin-portal-public-dns>` times out.
- From VPN, health check returns `200`; one admin logs in successfully.

**5. Rollback**
Trigger: admins cannot reach the portal over VPN within 15 minutes. Steps: `aws ec2 authorize-security-group-ingress --group-id <sg-id> --protocol tcp --port 443 --cidr 0.0.0.0/0`. Time: 2 minutes. Data loss: none.

**7. Post-implementation:** implemented 19:12 UTC, success, no deviations. Evidence: `sg-before.json`, `sg-after.json`, curl outputs, CAB minutes. Pen test finding closed after retest.

## Done when
- [ ] Type and risk set using the rules above.
- [ ] Every impact question answered; "N/A" explained.
- [ ] Plan has exact commands with dry-run or plan output attached for destructive steps.
- [ ] Verification states expected output, and rollback has a trigger and a time.
- [ ] Approvals recorded before the window (emergency: within 2 business days after).
- [ ] Implementer is not the only approver (separation of duties).
- [ ] Before/after evidence saved with the record.
- [ ] Emergency changes reviewed at next CAB.
