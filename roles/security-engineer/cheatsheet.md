# Security Engineer (product / AppSec) cheatsheet

The scans, queries and checks used most for application and supply-chain security.
Use when: you need the exact command now. Read-only unless marked ⚠️. Replace `<placeholders>`.

## 1. Static analysis (semgrep)
```bash
semgrep scan --config p/default --metrics=off                               # broad starter ruleset
semgrep scan --config p/owasp-top-ten --config p/secrets --error .          # non-zero exit on findings (CI)
semgrep scan --config p/default --baseline-commit origin/main               # only findings introduced since main
semgrep scan --config ./rules/ --sarif --output semgrep.sarif               # custom rules, SARIF for code scanning upload
semgrep --test ./rules/                                                     # run rule unit tests (rule.yaml + annotated test file)
semgrep scan --config p/default --severity ERROR                            # high-severity rules only
```
Minimal custom rule (`rules/no-pickle-load.yaml`):
```yaml
rules:
  - id: no-untrusted-pickle-load
    languages: [python]
    severity: ERROR
    message: pickle / joblib load executes code from the file (CWE-502). Use a safe format.
    pattern-either:
      - pattern: pickle.load(...)
      - pattern: pickle.loads(...)
      - pattern: joblib.load(...)
    metadata: { cwe: "CWE-502" }
```

## 2. Dependencies (SCA) and SBOM
```bash
osv-scanner scan source -r .                       # osv-scanner v2 syntax; lockfiles across ecosystems
trivy fs --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed .
npm audit --omit=dev                               # runtime deps only
npm ls <package>                                   # who pulls it in (direct or transitive)
npm explain <package>                              # dependency path detail
pip-audit -r requirements.txt
govulncheck ./...                                  # Go: only reports vulns in code paths you call
mvn dependency:tree -Dincludes=<groupId>:<artifactId>
dotnet list package --vulnerable --include-transitive
syft dir:. -o cyclonedx-json > sbom.cdx.json       # SBOM
grype sbom:sbom.cdx.json --fail-on high            # scan SBOM
```
Prioritize with exploit data:
```bash
curl -s "https://api.first.org/data/v1/epss?cve=<CVE-ID>" | jq '.data[0] | {cve, epss, percentile}'
curl -s https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json | jq -r '.vulnerabilities[] | select(.cveID=="<CVE-ID>") | .cveID + " KEV since " + .dateAdded'
```

## 3. Secrets
```bash
gitleaks git --redact -v .                                    # scan full git history (gitleaks 8.19+; older: gitleaks detect)
gitleaks dir --redact .                                       # scan working tree files only
trufflehog git file://. --only-verified                       # verifies live credentials against providers
trufflehog github --org=<org> --only-verified                 # whole org (needs token in env)
git log --all -p -S '<partial-secret>' --format='%H %an %ad'  # which commits added / removed a string
```
```bash
# GitHub: open secret scanning alerts in a repo / org
gh api "/repos/<owner>/<repo>/secret-scanning/alerts?state=open" --paginate --jq '.[] | [.number, .secret_type_display_name, .created_at, .html_url] | @tsv'
gh api "/orgs/<org>/secret-scanning/alerts?state=open" --paginate --jq '.[] | [.repository.full_name, .secret_type, .created_at] | @tsv'
gh api "/repos/<owner>/<repo>" --jq .security_and_analysis    # preview current settings
# ⚠️ enable secret scanning and push protection on a repo
gh api -X PATCH "/repos/<owner>/<repo>" -f "security_and_analysis[secret_scanning][status]=enabled" -f "security_and_analysis[secret_scanning_push_protection][status]=enabled"
```

## 4. GitHub security alerts and repo posture
```bash
gh api "/repos/<owner>/<repo>/dependabot/alerts?state=open&severity=critical" --paginate --jq '.[] | [.number, .dependency.package.name, .security_advisory.cve_id, .security_vulnerability.first_patched_version.identifier] | @tsv'
gh api "/orgs/<org>/dependabot/alerts?state=open&severity=critical,high" --paginate --jq '.[] | [.repository.full_name, .dependency.package.name, .security_advisory.ghsa_id] | @tsv'
gh api "/repos/<owner>/<repo>/code-scanning/alerts?state=open" --paginate --jq '.[] | [.number, .rule.id, .rule.security_severity_level, .most_recent_instance.location.path] | @tsv'
gh api "/repos/<owner>/<repo>/branches/<branch>/protection" --jq '{reviews: .required_pull_request_reviews.required_approving_review_count, codeowners: .required_pull_request_reviews.require_code_owner_reviews, status: .required_status_checks.contexts}'
gh api "/repos/<owner>/<repo>/rulesets" --jq '.[] | [.id, .name, .enforcement] | @tsv'    # repository rulesets (newer than branch protection)
gh api "/repos/actions/checkout/commits/<tag>" --jq .sha    # resolve an action tag to a commit SHA for pinning
gh secret list --repo <owner>/<repo>                     # names only, values never shown
```
Pin third-party actions by full SHA: `uses: actions/checkout@<40-char-sha> # <tag>`.

## 5. Containers and IaC
```bash
trivy image --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 <image>:<tag>
trivy config --severity HIGH,CRITICAL .                  # Dockerfile, k8s YAML, Terraform, Helm
checkov -d . --compact --quiet                           # IaC misconfigurations
hadolint Dockerfile                                      # Dockerfile best practice lint
kubectl auth can-i --list --as=system:serviceaccount:<ns>:<sa>   # what the app's service account can do
```

## 6. Dynamic testing (staging only, with authorization)
```bash
docker run --rm -t ghcr.io/zaproxy/zaproxy:stable zap-baseline.py -t https://<staging-host>          # passive scan, safe for CI
docker run --rm -v "$(pwd)":/zap/wrk:rw -t ghcr.io/zaproxy/zaproxy:stable zap-api-scan.py -t /zap/wrk/openapi.json -f openapi -r api-report.html   # active API scan
docker run --rm -t ghcr.io/zaproxy/zaproxy:stable zap-full-scan.py -t https://<staging-host>         # ⚠️ active attacks; never against prod without RoE
```
Quick manual checks:
```bash
curl -sI https://<host> | grep -iE "strict-transport|content-security|x-content-type|x-frame|set-cookie"   # headers and cookie flags
curl -s -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer <token-user-A>" https://<host>/api/orders/<order-id-of-user-B>   # IDOR: expect 403/404
echo '<jwt>' | cut -d. -f2 | tr '_-' '/+' | base64 -d 2>/dev/null; echo     # read JWT claims (check alg, aud, exp)
openssl s_client -connect <host>:443 -servername <host> </dev/null 2>/dev/null | openssl x509 -noout -subject -issuer -dates
```

## 7. Decision tables

### Vulnerability priority (product code and dependencies)
SLAs and the EPSS cut-off are a suggested default, tune to your environment.

| Condition | Priority | Fix SLA |
|---|---|---|
| In CISA KEV, or exploitation seen, and reachable / internet-facing | P0 | 72 h |
| Critical CVSS, reachable, EPSS above 0.1 | P1 | 7 d |
| High, reachable | P2 | 30 d |
| Not reachable (function not called, component not loaded) | P3 | Next routine upgrade, max 90 d |
| No fix available | Mitigate (WAF rule, config, feature flag) and track | Review weekly |

### SAST finding triage
| Question | If yes |
|---|---|
| Does user-controlled data reach the sink? | Real; fix |
| Is there a sanitizer / framework protection the rule does not know? | False positive; add rule exception with reason, or improve the rule |
| Is the code dead or test-only? | Mark won't fix with reason; consider excluding test paths |
| Same pattern in many places? | Fix with a shared helper and add a blocking custom rule |

### Secret found
| Where | First action |
|---|---|
| Public repo, any time | Rotate now, then everything else |
| Private repo | Rotate within the day; check who had clone access |
| Push blocked by push protection | Nothing leaked; remove from commit and push again |
| Logs, tickets, chat | Rotate, then purge or restrict the record |

### Common CWE to fix pattern
| CWE | Fix pattern |
|---|---|
| CWE-89 SQL injection | Parameterized queries / ORM bind params; never string-build SQL |
| CWE-79 XSS | Framework auto-escaping; no `dangerouslySetInnerHTML` / `v-html` with user data; CSP |
| CWE-639 / CWE-862 IDOR / missing authz | Authorize every object access by owner or tenant in a shared layer |
| CWE-918 SSRF | Allow-list destinations; resolve and block private / link-local ranges; no redirects followed |
| CWE-502 deserialization | Safe formats (JSON with schema); never native deserialization of untrusted input |
| CWE-22 path traversal | Resolve canonical path and check prefix; use IDs not file names |
| CWE-798 hard-coded credentials | Secret manager / workload identity |
| CWE-352 CSRF | SameSite cookies plus anti-CSRF token for cookie-auth state changes |
