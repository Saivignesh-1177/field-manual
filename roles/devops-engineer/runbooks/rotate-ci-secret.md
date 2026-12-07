# Runbook: rotate a CI secret

Purpose: replace a secret used by CI/CD (planned rotation or suspected leak) without breaking pipelines, and prove the old value no longer works.

Use when: scheduled rotation is due, a secret appeared in a log/commit/artifact, a team member with access left, or a third-party action/plugin used by the pipeline was compromised.

## Trigger

- Inventory shows rotation due within 7 days, or
- Secret scanning alert / log exposure / compromise report (emergency path: skip the dual-key window, revoke first).

## Preconditions

- Secret inventory row for this secret: store, owner, consumers, how to issue a new value at the provider.
- Rights to issue credentials at the provider and to write CI secrets (`gh secret set`) for the repo/environment/org.

## Step 0: can it be deleted instead?

If the secret is a cloud credential (AWS keys, Azure client secret, GCP SA key), the right fix is OIDC federation. Do the rotation now if leaked, then schedule the move to OIDC and delete the secret entirely.

## Steps

### 1. Scope the blast radius

```bash
gh secret list                     # repo
gh secret list --env production    # environment
gh secret list --org <org>         # org (check which repos can see it in the UI or API)
gh api orgs/<org>/actions/secrets/<NAME>/repositories --jq '.repositories[].full_name'   # repos with access to a selected-visibility org secret
grep -rn '<NAME>' .github/workflows                                                        # which workflows reference it
```

For a leak: find every run that could read it since exposure time (workflows referencing the secret, or any job in a repo that used a compromised action).

### 2. Issue the new credential at the provider

Planned rotation uses two-key overlap: create new, switch consumers, then revoke old.

| Provider | Create new | Revoke old |
|---|---|---|
| AWS IAM user key | `aws iam create-access-key --user-name <user>` | ⚠️ `aws iam update-access-key --user-name <user> --access-key-id <old> --status Inactive` (then delete after 7 days, suggested default) |
| Entra app secret | `az ad app credential reset --id <app-id> --append --display-name ci-<yyyymmdd> --years 1` | ⚠️ `az ad app credential delete --id <app-id> --key-id <old-key-id>` |
| GCP SA key | `gcloud iam service-accounts keys create key.json --iam-account=<sa-email>` | ⚠️ `gcloud iam service-accounts keys disable <old-key-id> --iam-account=<sa-email>` then `delete` |
| SaaS API token / PAT | provider UI or API | provider UI or API |

`--append` keeps the existing Entra secret valid during overlap; without it, `credential reset` replaces all existing secrets at once.

### 3. Update CI

```bash
gh secret set <NAME> --env production < new-value.txt          # from file; avoids shell history
gh secret set <NAME> --org <org> --visibility selected --repos <repo1>,<repo2> < new-value.txt
shred -u new-value.txt 2>/dev/null || rm -f new-value.txt       # remove local copy
```

```powershell
# Windows: read from file, then remove it
Get-Content .\new-value.txt -Raw | gh secret set <NAME> --env production
Remove-Item .\new-value.txt
```

Also update any other store that holds a copy (Key Vault, Secrets Manager, deploy tool). The inventory lists them.

### 4. Prove the new value works

```bash
gh workflow run <workflow>.yml --ref main
gh run watch <run-id>
```

### 5. Revoke the old value

Planned: after the first successful run on the new value. Leak: immediately in step 2, accept the short outage.

### 6. Check for use of the old value

| Provider | Query |
|---|---|
| AWS | `aws cloudtrail lookup-events --lookup-attributes AttributeKey=AccessKeyId,AttributeValue=<old-key-id> --max-results 50` |
| Entra | Sign-in logs, service principal sign-ins filtered by app ID and credential key ID (Graph: `Get-MgAuditLogSignIn` with filter on `appId`; service principal sign-ins need the beta endpoint) |
| GCP | `gcloud logging read 'protoPayload.authenticationInfo.serviceAccountKeyName:"<old-key-id>"' --freshness=30d` |
| GitHub PAT | org audit log (REST API needs GitHub Enterprise Cloud): hash = `echo -n <token> \| openssl dgst -sha256 -binary \| base64`, URL-encode it (`+` to `%2B`, `/` to `%2F`, `=` to `%3D`), then `gh api 'orgs/<org>/audit-log?phrase=hashed_token:"<url-encoded-hash>"'` |

Use from an IP or user agent that is not your CI: incident. Escalate to Security with the evidence.

### 7. Update inventory

Last rotated date, next due date, key ID (not the value).

## Verification

- [ ] Pipelines that use the secret green on the new value
- [ ] Old value rejected by the provider (test with a call that should now fail with 401/403, from a safe machine)
- [ ] No use of the old value after revocation in provider logs
- [ ] Inventory updated

## Rollback

Planned rotation: if the new value fails and the old is still active, set the CI secret back to the old value and investigate. Leak: no rollback to the old value; fix forward.

## Evidence to keep

- Old/new key IDs (never values), timestamps of create/switch/revoke
- Provider log query results
- Run URLs proving the switch
- Incident ID if leak-driven

Controls: NIST 800-53 IA-5(1), IA-5(7), AC-2(3), IR-4, AU-6.
