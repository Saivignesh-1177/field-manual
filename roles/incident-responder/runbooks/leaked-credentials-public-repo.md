---
title: Leaked Credentials in a Public Repository
role: incident-responder
type: runbook
version: 1.0
owner: <ir-team-lead>
last_reviewed: 2026-12-07
next_review: 2027-06-07
---

# Leaked Credentials in a Public Repository

Revokes and replaces a secret pushed to a public repository, checks whether it was used, then cleans the history.

Use when: secret scanning, a provider notice (for example an AWS quarantine policy on a key), or an outside report says a credential is public.

ATT&CK: T1552.001 Unsecured Credentials: Credentials In Files, followed by T1078.004 if used.

## Trigger

- GitHub secret scanning or push protection bypass alert.
- Cloud provider notice that a key was found public.
- External researcher or bug bounty report.

## Preconditions

- Owner of the credential and of the consuming systems is reachable (or you have authority to break them).
- `gh` CLI authenticated with access to the org's secret scanning alerts.

## Steps

1. Get the alert details: which secret, where, since when.

   ```bash
   gh api "repos/<owner>/<repo>/secret-scanning/alerts?state=open" --jq '.[] | [.number, .secret_type, .created_at, .html_url] | @tsv'
   gh api repos/<owner>/<repo>/secret-scanning/alerts/<alert-number>/locations
   ```

   Record commit SHA, path and the time the commit became public (push time or visibility change, whichever is later). Treat that as the start of exposure. Automated scrapers find secrets within minutes.
2. Revoke or rotate the secret first. Rotation is the containment; history cleanup is not. Examples:

   ```bash
   # AWS access key: deactivate, then issue a replacement
   aws iam list-access-keys --user-name <user-name>      # preview: confirm the key ID and current status
   # ⚠️ breaks every consumer of this key
   aws iam update-access-key --user-name <user-name> --access-key-id <access-key-id> --status Inactive
   aws iam create-access-key --user-name <user-name>      # only if a long-lived key is still required
   ```

   ```bash
   # Azure app secret: list, then remove the leaked one by key ID after a new one is in place
   az ad app credential list --id <app-id> --output table
   az ad app credential reset --id <app-id> --append      # new secret, existing ones kept
   # ⚠️ after consumers are updated:
   az ad app credential delete --id <app-id> --key-id <key-id>
   ```

   For a GitHub token, revoke it in the token owner's settings or through the org's personal access token management; for third-party API keys, use that provider's console.
3. Update consumers with the new secret (for GitHub Actions: `gh secret set <name> --repo <owner>/<repo>`), and confirm they work.
4. Check for use during the exposure window. AWS:

   ```bash
   aws iam get-access-key-last-used --access-key-id <access-key-id>
   aws cloudtrail lookup-events --lookup-attributes AttributeKey=AccessKeyId,AttributeValue=<access-key-id> \
     --start-time <exposure-start-utc> --query "Events[].[EventTime,EventName,Username]" --output text
   ```

   Azure service principal:

   ```kusto
   AADServicePrincipalSignInLogs
   | where TimeGenerated > datetime(<exposure-start-utc>) and AppId == "<app-id>"
   | project TimeGenerated, IPAddress, ResultType, ResourceDisplayName
   ```

   Any use from outside known ranges: declare an incident and run [cloud-account-compromise](cloud-account-compromise.md).
5. Reduce exposure of the content. ⚠️ Visibility changes affect forks, stars and watchers; confirm with the repo owner first.

   ```bash
   gh repo view <owner>/<repo> --json visibility,isFork      # read first
   gh repo edit <owner>/<repo> --visibility private --accept-visibility-change-consequences
   ```

6. ⚠️ Rewrite history only after rotation, and only if the repo owner agrees. It breaks every clone. Using `git filter-repo` on a fresh mirror clone:

   ```bash
   git clone --mirror https://github.com/<owner>/<repo>.git
   cp -r <repo>.git <repo>-pre-rewrite.git                 # untouched copy for evidence and rollback
   cd <repo>.git
   git filter-repo --replace-text ../replacements.txt --dry-run   # preview: writes original and filtered streams under .git/filter-repo/
   git filter-repo --replace-text ../replacements.txt     # file lists literal secrets to redact, one per line
   git push --force --mirror                               # ⚠️ destructive to remote history
   ```

   GitHub rejects pushes to read-only `refs/pull/*`; those errors are expected and the branch and tag rewrites still apply. Public forks and cached views keep the old commits. Ask GitHub Support to remove cached views and dangling commits if the content matters beyond the secret.
7. Resolve the alert with the reason:

   ```bash
   gh api -X PATCH repos/<owner>/<repo>/secret-scanning/alerts/<alert-number> -f state=resolved -f resolution=revoked
   ```

8. Hand prevention to the owner: push protection on, move to short-lived federated credentials (OIDC) where possible.

## Verification

- Old secret fails authentication (test with a harmless read call, for example `aws sts get-caller-identity` with the old key returns an error).
- Consumers run on the new secret.
- No use of the old secret from unknown sources in the exposure window, or an incident is open.
- Secret scanning alert resolved as revoked.

## Rollback

- Reactivating a leaked secret is not a valid rollback. If a consumer broke, fix the consumer with the new secret.
- History rewrite cannot be undone except from the pre-rewrite copy of the mirror clone (`<repo>-pre-rewrite.git`); keep that clone in the evidence store until closure.

## Evidence to keep

- Alert JSON and locations output, commit SHA, exposure start time.
- Key last-used and CloudTrail or sign-in log exports for the exposure window.
- Rotation times per secret.

## Escalate when

- The secret was used by anyone other than its expected consumers.
- The secret grants admin, production data access, or signing ability (code signing, token signing keys).
- The repository also contained customer data or personal data.
