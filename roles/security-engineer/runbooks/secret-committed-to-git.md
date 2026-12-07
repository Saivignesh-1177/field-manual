# Runbook: secret committed to git

Revoke, replace and clean up a credential that was committed to a repository, in that order.
Use when: secret scanning alert, gitleaks / trufflehog hit, a developer reports "I pushed a key", or a push protection bypass is logged.

ATT&CK: T1552.001 (Credentials in Files), T1078 (Valid Accounts). Controls: NIST IA-5, IA-5(7), IR-4, SA-11; CWE-798; SSDF PS.1.

## Rule zero
Rotation is the fix. Removing the secret from history does not un-leak it: forks, clones, CI caches, pull request refs and scrapers keep copies. Do step 2 before step 4, always.

## Trigger
- GitHub secret scanning alert (including partner-validated alerts) or push protection bypass
- CI secret scan failure on a merged commit
- Report from a person

## Preconditions
- Know the secret type and its issuer (cloud provider, SaaS, database, internal service)
- Access or a contact who can rotate it
- Repo admin for history cleanup (step 4)

## Steps

### 1. Assess (10 min)
| Question | How |
|---|---|
| What is it and is it live? | Secret type from the alert; `trufflehog git file://. --only-verified` verifies many types without you using the key |
| Where and since when? | `git log --all -p -S '<first-8-chars>' --format='%H %ad %an'` |
| Who could see it? | Public repo = the internet; private = everyone with read, forks, CI logs, mirrors |
| Is it in other places? | Org search: `gh search code "<first-8-chars>" --owner <org>` |

```bash
gh api "/repos/<owner>/<repo>/secret-scanning/alerts?state=open" --jq '.[] | [.number, .secret_type, .validity, .created_at] | @tsv'
gh api "/repos/<owner>/<repo>/secret-scanning/alerts/<number>/locations" --jq '.[] | .details | [.path, .start_line, .commit_sha] | @tsv'
```

### 2. Revoke and replace (do now)
| Secret type | Action |
|---|---|
| AWS access key / Azure SP secret / storage key | Follow [leaked access key](../../cloud-security-engineer/runbooks/leaked-access-key.md) |
| GitHub token (PAT, app key) | Revoke in settings or by the owner; for org-owned fine-grained PATs, org admins can revoke via the API |
| SaaS API key (payments, email, chat) | Roll key in vendor console; check vendor audit log for use |
| Database password | Change password; check DB audit log; restrict network if possible |
| Private key / certificate | Revoke certificate, issue new key pair; for SSH keys remove from `authorized_keys` and deploy keys |
| Signing key | Rotate, re-sign artifacts, publish revocation if public consumers verify |
| Internal service token | Rotate in secret manager; restart consumers |

Put the new secret in the secret manager (Key Vault, Secrets Manager, GitHub Actions secrets / environments). Better: replace with workload identity / OIDC so there is no secret.

### 3. Check for misuse
Use the issuer's logs for the exposure window: CloudTrail / Entra sign-ins for cloud keys, vendor audit logs for SaaS, DB logs. Unknown IPs or actions mean incident: hand to SOC with timeline.

### 4. Remove from code and (when needed) history
Remove from the working tree in a normal PR, replacing with a reference to the secret store.

History rewrite is worth it only when: the repo is public or will become public, or policy requires it. It is disruptive for every clone.
```bash
# Work on a fresh mirror clone
git clone --mirror https://github.com/<owner>/<repo>.git
cd <repo>.git
# replacements.txt: one literal per line, e.g.  <the-secret>==>REMOVED
git filter-repo --replace-text ../replacements.txt              # requires git-filter-repo installed
git log --all -p -S '<first-8-chars>' | head                    # dry check: should print nothing
# ⚠️ rewrites history for everyone; coordinate, then
git push --force --mirror
```
After a force push:
- Ask GitHub Support to remove cached views and PR refs if the repo is public (they hold old commits).
- Every collaborator re-clones; old clones re-introduce the secret if they push.
- Forks keep the old history; contact fork owners for public repos.

### 5. Close the alert correctly
```bash
gh api -X PATCH "/repos/<owner>/<repo>/secret-scanning/alerts/<number>" -f state=resolved -f resolution=revoked -f resolution_comment="Rotated <date>, ticket <id>"
```
Use `revoked` only after step 2 is done. `false_positive` and `used_in_tests` need a real reason.

### 6. Prevent
- Push protection on for the org (blocks most patterns before they land)
- Pre-commit hook: `gitleaks git --pre-commit --staged --redact` or the `pre-commit` framework gitleaks hook
- Custom secret scanning patterns for internal token formats
- Move the consuming app to workload identity

## Verification
- Old secret fails authentication (test from a safe place or check issuer shows it revoked)
- Consumers healthy on the new secret
- `gitleaks git --redact .` clean on the default branch (and history, if rewritten)
- Alert resolved as revoked with ticket link

## Rollback
None for revocation: a leaked secret does not come back. If the consumer breaks, fix forward with the new secret.

## Evidence to keep
- Alert ID, commit SHA, exposure window, visibility (public / private)
- Rotation time and who did it
- Misuse check results with log queries
- History rewrite decision and, if done, the push time
