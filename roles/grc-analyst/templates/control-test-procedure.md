---
template: control-test-procedure
owner: <GRC lead role>
version: 1.0
last_reviewed: <YYYY-MM-DD>
next_review: <YYYY-MM-DD>
classification: Internal
---

# Control Test Procedure and Workpaper

Purpose: a repeatable test that tells you, with evidence, whether one control is designed correctly and ran all period.
Use when: internal control testing, audit readiness dry runs, re-testing after remediation, or writing procedures an external auditor can reperform. Pair with [evidence-request-list.md](evidence-request-list.md).

> One workpaper per control per test period. Write the procedure so someone who has never seen the system could reperform it and reach the same result.

## 1. Control header

| Field | Value |
|---|---|
| Control ID | <internal ID> |
| Control statement | <who does what, how often, to what population, producing what record> |
| Control owner (role) | |
| Type | Preventive / Detective / Corrective |
| Nature | Manual / Automated / IT-dependent manual |
| Frequency | Per event / Daily / Weekly / Monthly / Quarterly / Annual |
| Framework mapping | <from [control-crosswalk.md](control-crosswalk.md)> |
| Test period | <start> to <end> |
| Tester (role) | must not be the control owner |

> A good control statement answers: who, what, when, how, and what evidence is left behind. "Access is reviewed" is not a control statement. "Each quarter, the system owner reviews all accounts in <system> against HR records and records approve/remove decisions in the review ticket; removals are completed within 5 business days" is.

## 2. Test of design

| Step | Procedure | Result |
|---|---|---|
| D1 | Read the policy and procedure. Confirm they require the control as stated. | |
| D2 | Walk through one instance with the owner. Observe the record it produces. | |
| D3 | Ask: if this ran perfectly, does it address the risk it maps to? List any gap. | |

Design conclusion: Effective / Ineffective (stop here if ineffective, raise a finding).

## 3. Test of operating effectiveness

| Step | Procedure |
|---|---|
| O1 | Obtain the full population for the period from the system of record. Record source, query, count, timestamp. |
| O2 | Check completeness: reconcile count to a second source (for example HR headcount, ticket system, cloud API). |
| O3 | Select sample per sample table in [../cheatsheet.md](../cheatsheet.md). Use a random method and record the seed or method. |
| O4 | For each sample item, test the attributes in section 4. |
| O5 | Record exceptions. For each, find root cause and decide: isolated or systemic. |
| O6 | Conclude. |

## 4. Attributes tested

| Attr | Question | Pass condition |
|---|---|---|
| A | <for example: approval recorded before access granted?> | |
| B | <approver independent of requester?> | |
| C | <performed within SLA?> | |
| D | <evidence retained?> | |

## 5. Sample results

| # | Sample item | A | B | C | D | Evidence ref | Notes |
|---|---|---|---|---|---|---|---|
| 1 | | | | | | | |

## 6. Conclusion

| Field | Value |
|---|---|
| Exceptions | <n> of <sample size> |
| Conclusion | Effective / Effective with exceptions / Ineffective |
| Finding raised | POA-<id> or none |
| Reviewer sign-off (role, date) | |

## Worked example

> Fictional. Control CHG-02, Example Payments Ltd.

**Header**

| Field | Value |
|---|---|
| Control ID | CHG-02 |
| Control statement | Every change merged to the default branch of production repositories requires at least one approving review by someone other than the author, and passing required status checks, enforced by repository rulesets. |
| Owner | Engineering Productivity Lead |
| Type / Nature / Frequency | Preventive / Automated with manual review / Per event |
| Mapping | NIST CM-3, CM-5; ISO 8.32; SOC 2 CC8.1; PCI 6.5.1 |
| Test period | 2026-07-01 to 2026-09-30 |
| Tester | GRC Analyst |

**Design:** Ruleset "prod-default" on 14 production repositories requires 1 approval, dismisses stale approvals, requires status checks "build" and "sast", bypass list contains only the break-glass team. Walkthrough of PR #4412 confirmed. Design effective.

**Population:**
```bash
for r in $(cat prod-repos.txt); do
  gh pr list --repo <org>/$r --state merged --search "merged:2026-07-01..2026-09-30" \
    --limit 1000 --json number,mergedAt,author --jq ".[] | [\"$r\", .number, .mergedAt, .author.login] | @tsv"
done > population-chg02.tsv
wc -l population-chg02.tsv   # 1,312 merged PRs
```
Completeness: compared to deployment count in the CD tool for the same period (1,298 deploys; difference is 14 docs-only PRs with no deploy). Reconciled.

**Sample:** 40 items, selected with `shuf -n 40 --random-source=<(yes 20261001) population-chg02.tsv`.

**Attributes:** A approval exists before merge; B approver differs from author and from last committer; C required checks passed; D ruleset unchanged during period (`gh api repos/<org>/<repo>/rulesets` plus org audit log query for ruleset changes).

**Results (excerpt):**

| # | Item | A | B | C | D | Evidence | Notes |
|---|---|---|---|---|---|---|---|
| 1 | payments-api #4398 | Y | Y | Y | Y | ev/CHG-02/01.json | |
| 17 | ledger #1120 | Y | N | Y | Y | ev/CHG-02/17.json | Approver pushed final commit after approving; stale-approval rule did not fire because push was by approver |
| 40 | web-checkout #902 | Y | Y | Y | Y | ev/CHG-02/40.json | |

**Conclusion:** 1 exception in 40. Root cause is a ruleset setting gap (most recent push must be approved by someone other than the pusher was not enabled). Systemic design gap, not isolated. Conclusion: Effective with exceptions. POA-2026-081 raised to enable "require approval of the most recent reviewable push" on all production rulesets; re-test 25 items after fix.

## Done when

- [ ] Control statement names who, what, when, population and record.
- [ ] Tester is independent of the control owner.
- [ ] Population source, query and count recorded, and completeness reconciled.
- [ ] Sample method is random and reproducible.
- [ ] Every attribute has a pass condition stated before testing.
- [ ] Every exception has a root cause and an isolated or systemic call.
- [ ] Evidence files are hashed and referenced by path.
- [ ] Conclusion reviewed and signed by a second person.
- [ ] Findings logged in the [POA&M](poam.md).
