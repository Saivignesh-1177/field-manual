# Runbook: pipeline broken after an action / plugin update

Purpose: restore a red pipeline caused by a third-party GitHub Action (or CI plugin) update, and decide whether the update is a bug or a supply-chain compromise.

Use when: a pipeline that was green fails right after Dependabot/Renovate bumped an action, or after an action referenced by tag changed under you.

## Trigger

- Default-branch pipeline fails; the diff since the last green run touches `uses:` lines, or
- No diff in your repo, but an action is referenced by a mutable tag (`@v4`, `@main`) and its upstream moved.

## Preconditions

- Write access to the repo; ability to disable workflows.
- Last green run ID known (`gh run list --branch main --status success --limit 1`).

## Steps

### 1. Find what changed (5 min)

```bash
gh run list --branch main --limit 10
gh run view <failed-run-id> --log-failed | head -100
git log --oneline <last-green-sha>..HEAD -- .github/
git diff <last-green-sha> HEAD -- .github/workflows/
```

If no workflow diff: list actions used by tag and check if the tag moved.

```bash
grep -rhoE 'uses:\s*[^./][^ ]+@[^ ]+' .github/workflows | sort -u
gh api repos/<action-owner>/<action-repo>/git/ref/tags/<tag> --jq '.object.sha'   # current SHA behind the tag (annotated tags point to a tag object)
```

### 2. Compromise check (do this before "just pinning back")

Signs of a malicious update rather than a bug:

| Signal | Where to look |
|---|---|
| Tag re-pointed to a commit not on the action's default branch | `gh api repos/<o>/<r>/compare/<default-branch>...<sha> --jq .status` ("behind" or "identical" means the SHA is on the default branch; "ahead" or "diverged" means it is not) |
| New step that downloads and runs a script, or base64 blobs | action source at the new SHA |
| Logs show secrets printed (even encoded), or unexpected network calls | `gh run view --log` for the failing and the last few successful runs |
| GitHub advisory or community reports for the action | GitHub Advisory Database, action repo issues |

If any signal is present: treat as a security incident.
1. ⚠️ Disable affected workflows org-wide: `gh workflow disable <workflow> -R <org>/<repo>` per repo, or block the action in the org allowed-actions policy.
2. List every run that used the bad SHA since it appeared; every secret those jobs could read is compromised.
3. Rotate those secrets (`rotate-ci-secret.md`), page Security, keep logs.

### 3. Restore green (bug case)

Pin back to the last known good SHA with a version comment:

```yaml
- uses: <action-owner>/<action-repo>@<40-char-good-sha> # v4.1.7
```

```bash
git switch -c fix/pin-<action>-back
# edit workflow(s)
git commit -am "ci: pin <action> back to <good-sha> (v<x>) after breaking update"
gh pr create --fill --label ci
```

Do not switch to `@main` or a floating tag to get green.

### 4. Understand the break

- Read the action's release notes between the two versions: renamed inputs, changed defaults, Node runtime bump, removed outputs.
- Common ones: `actions/upload-artifact` / `download-artifact` v4 artifact immutability and name rules; `actions/checkout` credential persistence defaults; runner image updates removing a tool.
- Reproduce in a branch with the new version and fix your usage.

### 5. Re-upgrade properly

- Open a PR that upgrades to the new SHA plus the required usage changes.
- Configure Renovate/Dependabot to group action updates and include changelogs; require CI to pass on the update PR before merge.

## Verification

- [ ] Default branch green on two consecutive runs
- [ ] All third-party `uses:` pinned to SHAs (`grep -rnE 'uses:\s*[^./][^@]+@' .github/workflows | grep -vE '@[0-9a-f]{40}'` returns nothing)
- [ ] If compromise suspected: secrets rotated and confirmed by Security

## Rollback

Revert the pin-back PR if it caused other failures; the previous state is in git.

## Evidence to keep

- Failed and last-good run IDs
- Old and new action SHAs
- Compromise check result (and incident ID if opened)
- Link to fixing PRs

Controls: NIST 800-53 SR-3, SR-4, SR-11, SI-7, CM-3, IR-4.
