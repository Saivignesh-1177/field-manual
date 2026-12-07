# Runbook: SAST and DAST rollout

Roll out static and dynamic application security testing across repositories without flooding developers, then move from report-only to blocking on evidence.
Use when: introducing SAST / DAST for the first time, replacing a tool, or rescuing a rollout that developers ignore.

Controls: NIST SA-11, SA-11(1), SA-11(8), RA-5; SSDF PW.7, PW.8; OWASP SAMM Verification practices.

## Principles
- Developers see findings in the PR, on lines they changed, with a fix suggestion. Dashboards are for you, not them.
- Block only on rules with a proven true positive rate. Start with few.
- New findings block; existing findings go to a backlog with SLA (baseline). Otherwise nobody can merge on day one.
- DAST runs against staging with authentication, not anonymously against the login page.

## Preconditions
- Repo inventory with owner, language, risk tier, internet exposure
- CI templates you can change centrally (reusable workflows / pipeline templates)
- Code scanning (SARIF upload) or equivalent PR annotation support
- A staging environment per service with test accounts for DAST

## Phase 1: pilot (weeks 1-3)
1. Pick 5-10 repos: mixed languages, at least 2 high-tier services, teams willing to give feedback.
2. Add SAST as report-only. GitHub Actions example (reusable workflow in your org's `.github` repo):
```yaml
name: sast
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
  security-events: write
jobs:
  semgrep:
    runs-on: ubuntu-latest
    container: semgrep/semgrep
    steps:
      - uses: actions/checkout@<sha> # <tag>
      - run: semgrep scan --config p/default --sarif --output semgrep.sarif || true
      - uses: github/codeql-action/upload-sarif@<sha> # v4
        with:
          sarif_file: semgrep.sarif
```
Pin actions by SHA (resolve with `gh api /repos/<action-owner>/<action-repo>/commits/<tag> --jq .sha`).
3. Triage every pilot finding with the owning team; tag each as true positive, false positive, or won't fix with reason.
4. Compute per-rule true positive rate:
```bash
gh api "/repos/<owner>/<repo>/code-scanning/alerts?state=dismissed" --paginate --jq '.[] | [.rule.id, .dismissed_reason] | @tsv' | sort | uniq -c | sort -rn
gh api "/repos/<owner>/<repo>/code-scanning/alerts?state=fixed" --paginate --jq '.[].rule.id' | sort | uniq -c | sort -rn
```

## Phase 2: tune (weeks 3-5)
TP-rate cut-offs, coverage targets and phase lengths in this runbook are a suggested default, tune to your environment.

| Rule outcome in pilot | Action |
|---|---|
| TP rate ≥ 70% and severity high | Candidate for blocking |
| TP rate 30-70% | Keep report-only; improve rule (add sanitizers, narrow pattern) |
| TP rate < 30% | Disable in the shared config (`--exclude-rule <rule-id>`) with reason |
| Findings only in tests / generated code | Add path exclusions (`.semgrepignore`) |

Add 3-5 custom rules for your codebase's real bug patterns (from pentest and incident history), each with tests (`semgrep --test`).

## Phase 3: org rollout (weeks 5-10)
1. Ship the reusable workflow to all active repos in waves by team (bulk PRs via script, owned by teams).
2. Report-only for 2 weeks per wave; office hours available.
3. Track coverage:
```bash
gh repo list <org> --limit 1000 --no-archived --json name,pushedAt --jq '.[] | select(.pushedAt > "<yyyy-mm-dd>") | .name' > active-repos.txt
while read r; do n=$(gh api "/repos/<org>/$r/code-scanning/analyses?per_page=1" --jq 'length' 2>/dev/null || echo 0); echo "$r $n"; done < active-repos.txt
```

## Phase 4: blocking on new findings
Switch to baseline mode: only findings introduced by the PR fail the job.
```yaml
      - run: semgrep scan --config ./semgrep-blocking.yml --baseline-commit "${{ github.event.pull_request.base.sha }}" --error
        if: github.event_name == 'pull_request'
```
The checkout step needs `fetch-depth: 0` so the base commit exists locally. Make the job a required status check through a repository ruleset. Provide an override path: security-approved dismissal with reason in the code scanning UI, reviewed weekly.

## DAST track (parallel, starting phase 2)
1. Passive baseline in CI against each staging deploy (safe, fast):
```bash
docker run --rm -v "$(pwd)":/zap/wrk:rw -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t https://<staging-host> -c zap-rules.conf -r zap-baseline.html
```
   `zap-rules.conf` sets each rule to `IGNORE`, `WARN` or `FAIL`; generate a starter with `-g zap-rules.conf`.
2. Authenticated active API scan nightly on staging, from the OpenAPI spec:
```bash
docker run --rm -v "$(pwd)":/zap/wrk:rw -t ghcr.io/zaproxy/zaproxy:stable zap-api-scan.py -t https://<staging-host>/openapi.json -f openapi -r zap-api.html
```
   Pass an auth header via ZAP replacer config or the automation framework (`zap.sh -cmd -autorun plan.yaml`) so endpoints are tested as a logged-in user.
3. ⚠️ Never run active scans against production or shared environments without the [RoE](../templates/pentest-scope-rules-of-engagement.md) and owner approval; active scans create, modify and delete data.
4. Add custom checks for your highest-risk class (usually authorization): two-user tests that call each endpoint with another tenant's object IDs. Generic DAST does not find IDOR.

## Verification
- Coverage metric > 95% of active repos with SAST on default branch and PRs
- Blocking ruleset TP rate measured monthly ≥ 70%
- Median time to fix new SAST findings in PRs < 1 day (they block)
- DAST baseline runs on every staging deploy for internet-facing services

## Rollback
- Noisy blocking rule: move it from `semgrep-blocking.yml` to the report-only config the same day, then fix the rule
- CI outage from scanner: make the check non-required temporarily via ruleset (record the window), keep report-only scan running

## Evidence to keep
- Pilot triage data and per-rule TP rates
- Rule configs in git with change history and reasons for exclusions
- Coverage reports per month
- DAST reports per release for high-tier services
