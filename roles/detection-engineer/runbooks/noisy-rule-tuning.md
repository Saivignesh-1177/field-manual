---
title: Noisy rule tuning
role: detection-engineer
type: runbook
version: 1.0
owner: <detection-engineering-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Noisy rule tuning

Cut alert noise from a rule without losing the attacks it exists to catch.

Use when: a rule is in the weekly top 10 by volume, its false positive rate is above 80%, the SOC tags it as noisy, or a rule floods after a platform change.

## Trigger

Thresholds below are suggested defaults; tune to your environment.

- Weekly noise review (cheatsheet section 2) shows the rule in the top 10.
- SOC feedback tag "noisy" on 5 or more alerts from the same rule in a week.
- Flood: more than 10x the rule's 30-day daily median in one day.

## Preconditions

- Rule spec exists (if not, write it first: ../templates/detection-rule-spec.md).
- 30 days of alert history and incident classifications.
- Tuning record started: ../templates/tuning-record.md.

## Steps

1. **Flood check first.** If this is a sudden flood, find out whether something changed before tuning anything:
   ```kql
   SecurityAlert
   | where TimeGenerated > ago(14d) and AlertName == "<rule name>"
   | summarize Alerts = count() by bin(TimeGenerated, 1h)
   | render timechart
   ```
   A step change usually means a deployment, a new connector, a schema change, or an actual attack. Ask the SOC shift lead whether any of these alerts are open as incidents. Do not tune away a live attack.
2. **Contain the flood if needed.** If the SOC queue is unusable, lower severity to informational or route to the detection engineering queue through the pipeline. Do not disable. Record the time on the tuning record.
3. **Group the alerts by what drives them.** Find the entity or field values that explain most of the volume:
   ```kql
   SecurityAlert
   | where TimeGenerated > ago(30d) and AlertName == "<rule name>"
   | extend Ent = parse_json(Entities)
   | mv-expand Ent
   | extend EntType = tostring(Ent.Type),
            EntValue = coalesce(tostring(Ent.Name), tostring(Ent.Address), tostring(Ent.HostName))
   | where isnotempty(EntValue)
   | summarize Alerts = dcount(SystemAlertId) by EntType, EntValue
   | top 20 by Alerts
   ```
   Then go back to the raw source table and summarise by the fields in the rule logic (parent process, app ID, user agent, source IP range) to find the precise pattern.
4. **Pull the true positives.** List every alert from this rule linked to an incident classified TruePositive in the last 90 days (cheatsheet section 2 query, filtered to the rule). These are your regression set. If there are none, check older incidents and purple team results.
5. **Pick the fix, in this order of preference:**

   | Option | Use when | Risk |
   |---|---|---|
   | Fix logic | The rule matches something it was never meant to (wrong field, too broad a string match) | Low |
   | Enrich | Alerts are valid but slow to close; add context (asset owner, known admin, change ticket) so analysts close fast or automation closes | Low |
   | Narrow exclusion | One verified benign pattern explains most volume | Medium: scope it to the most specific field combination, set expiry |
   | Threshold or window | Volume comes from many low-count entities | Medium: check true positives still exceed threshold |
   | Convert to hunt | Signal is real but cannot be made precise enough for alerting | Coverage drops to level 2 |
   | Disable | Rule is obsolete (platform retired, technique covered elsewhere) | High: needs SOC lead approval and coverage map update |

6. **Write the change and replay it.** Run the new logic over the same 30 days. Compare alert count and confirm every true positive from step 4 still matches. Record both numbers on the tuning record.
7. **Peer review.** A second detection engineer asks: "what would an attacker need to control to land inside this exclusion?" If the answer is "something a normal user can control" (a file name, a command-line string, a user agent), the exclusion is too weak.
8. **Deploy through the pipeline** and restore severity and routing if you changed them in step 2.
9. **Tell the SOC** in the shift handover what changed and what they should now see.
10. **Check after 14 days** and fill the production section of the tuning record. Set a ticket for the exclusion expiry date.

## Verification

- Replay shows target volume reached and 100% of known true positives still fire.
- 14-day production FP rate under the rule's target (suggested default: under 50% per rule, trending to the team target; tune to your environment).
- Rule spec section 7 lists the new exclusion with scope and expiry.

## Rollback

- Revert the PR. The previous rule version redeploys from the repo.
- If an attack was missed because of the change, treat it as a detection failure: open a post-incident action and record it in the tuning record.

## Evidence to keep

- Tuning record with before, replay, and 14-day numbers.
- The queries used to group alerts and replay.
- PR link and reviewer approval.
- SOC lead approval when coverage was reduced.

## Escalate when

- Any alert in the flood looks like a real attack: hand to the SOC as an incident, pause tuning.
- The only workable fix reduces coverage of a priority technique: SOC lead and detection lead decide, and the decision goes on the coverage map gap list.
- The noise comes from a platform misconfiguration (for example, a service account failing auth every minute): ticket to the owning team; the fix belongs at the source, not in the rule.
