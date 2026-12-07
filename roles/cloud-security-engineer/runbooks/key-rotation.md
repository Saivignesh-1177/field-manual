# Runbook: KMS and Key Vault key rotation (scheduled and emergency)

Rotate customer-managed encryption keys in AWS KMS and Azure Key Vault, on schedule or because a key is suspected compromised.
Use when: setting up rotation policy, a CSPM check fails (FSBP KMS.4, MCSB DP-6), an annual crypto review, or key material / key access is suspected compromised.

Controls: NIST SC-12, SC-12(1), SC-13, SC-28, IR-4; MCSB DP-5, DP-6; FSBP KMS.4. Related ATT&CK: T1552 (Unsecured Credentials), T1486 (Data Encrypted for Impact, defended by purge protection and key deletion guards).

## Know what rotation does (read once)
| Fact | AWS KMS | Azure Key Vault |
|---|---|---|
| Rotation creates new key material, same key ID / name | Yes | Yes, new key version |
| Old material kept for decrypt | Yes, automatically | Yes, older versions stay enabled unless you disable them |
| Existing data re-encrypted | No | No |
| Services follow new version automatically | Yes for AWS services using the key ID | Only if the consumer uses a versionless key URI (Storage, SQL TDE, Disk Encryption Sets support auto-update when configured that way) |
| Imported key material / asymmetric / HMAC keys | Automatic rotation not supported; manual rotation by new key + alias move | Rotation policy works for Key Vault generated keys; BYOK needs manual import |

So: scheduled rotation limits how much data one key version protects. It does not fix a compromise of old material. A compromise needs re-encryption and disabling the old version.

## Preconditions
- AWS: key policy allows your role `kms:EnableKeyRotation`, `kms:RotateKeyOnDemand`, `kms:GetKeyRotationStatus`
- Azure: Key Vault Crypto Officer (RBAC mode) on the vault; purge protection on
- Inventory of consumers per key (CloudTrail `Decrypt` / `GenerateDataKey` callers, Key Vault diagnostic logs)

## Part A: scheduled rotation

### A1. Find keys without rotation
```bash
for k in $(aws kms list-keys --query "Keys[].KeyId" --output text); do
  m=$(aws kms describe-key --key-id "$k" --query "KeyMetadata.[KeyManager,KeySpec,Origin,KeyState]" --output text)
  case "$m" in CUSTOMER*SYMMETRIC_DEFAULT*AWS_KMS*Enabled*) echo "$k $(aws kms get-key-rotation-status --key-id "$k" --query KeyRotationEnabled --output text)";; esac
done
```
```bash
az keyvault key list --vault-name <vault> --query "[].{name:name,enabled:attributes.enabled}" -o table
az keyvault key rotation-policy show --vault-name <vault> --name <key>
```

### A2. Enable
AWS (rotation period 90 to 2560 days; default 365):
```bash
aws kms enable-key-rotation --key-id <key-id> --rotation-period-in-days 365
aws kms get-key-rotation-status --key-id <key-id>
```
Azure: write a policy file `policy.json`:
```json
{
  "lifetimeActions": [
    { "trigger": { "timeAfterCreate": "P330D" }, "action": { "type": "Rotate" } },
    { "trigger": { "timeBeforeExpiry": "P30D" }, "action": { "type": "Notify" } }
  ],
  "attributes": { "expiryTime": "P365D" }
}
```
```bash
az keyvault key rotation-policy update --vault-name <vault> --name <key> --value policy.json
```
Then confirm each consumer uses a versionless key reference:
```bash
az storage account show -n <account> -g <rg> --query "encryption.keyVaultProperties.{uri:keyVaultUri,name:keyName,version:keyVersion}"   # version empty = auto-update
```

### A3. Enforce
- AWS: Security Hub control KMS.4 enabled; Config rule `cmk-backing-key-rotation-enabled`
- Azure: built-in policies for key rotation policy and key expiration on Key Vault keys, assigned at MG scope in Audit then Deny

## Part B: emergency rotation (suspected compromise)

Compromise means: someone outside the allowed set could call Decrypt (key policy / RBAC was too broad), or key material was exported (BYOK source compromised, Managed HSM security domain leaked).

### B1. Cut access first
AWS: tighten the key policy. Save current policy:
```bash
aws kms get-key-policy --key-id <key-id> --policy-name default --output text > evidence/<key-id>-policy-before.json
```
Edit the JSON to remove the over-broad statement, then:
```bash
# ⚠️ wrong key policy can lock everyone out of the key; keep the account root / admin statement
aws kms put-key-policy --key-id <key-id> --policy-name default --policy file://policy-fixed.json
aws kms list-grants --key-id <key-id>
# ⚠️ per suspicious grant
aws kms revoke-grant --key-id <key-id> --grant-id <grant-id>
```
Azure:
```bash
az role assignment list --scope <vault-resource-id>/keys/<key> -o table
az role assignment list --scope <vault-resource-id> -o table
# ⚠️
az role assignment delete --assignee <object-id> --role "<role>" --scope <vault-resource-id>
```

### B2. Rotate now
```bash
aws kms rotate-key-on-demand --key-id <key-id>
aws kms list-key-rotations --key-id <key-id>
```
```bash
az keyvault key rotate --vault-name <vault> --name <key>
```

### B3. Re-encrypt data protected by the old version
| Data | How |
|---|---|
| S3 objects (SSE-KMS) | Copy objects in place with the same key (S3 Batch Operations copy job) so new data keys are generated under new material |
| EBS / RDS | Snapshot, copy snapshot with key, restore; or create a new key and migrate |
| Envelope-encrypted app data | App re-wraps data keys: decrypt with old, `GenerateDataKey` with new |
| Azure Storage / SQL TDE with CMK | Service re-wraps the account / database encryption key on version change; data is not re-encrypted, which is fine because the DEK never left the service |
| App data encrypted directly with a Key Vault key version | Decrypt with old version, encrypt with new, then disable the old version |

### B4. Retire the old version (Azure) or the old key (AWS manual rotation)
```bash
# Azure: disable the old version once no consumer references it
az keyvault key set-attributes --vault-name <vault> --name <key> --version <old-version> --enabled false
```
AWS automatic rotation does not let you disable one backing version. If old material must die, create a new key, move the alias, re-encrypt, then schedule deletion of the old key:
```bash
aws kms create-key --description "<purpose> v2" --key-usage ENCRYPT_DECRYPT
aws kms update-alias --alias-name alias/<name> --target-key-id <new-key-id>
aws kms disable-key --key-id <old-key-id>          # ⚠️ reversible; watch for Decrypt failures for 30 days
aws kms schedule-key-deletion --key-id <old-key-id> --pending-window-in-days 30   # ⚠️ irreversible after window
```

## Verification
- `get-key-rotation-status` true / `list-key-rotations` shows today's on-demand rotation
- `az keyvault key show --vault-name <vault> --name <key> --query key.kid` returns the new version
- No `Decrypt` failures (`DisabledException`, `KMSInvalidStateException`, `AccessDeniedException`) in CloudTrail from legitimate consumers
- Consumers referencing pinned versions updated

## Rollback
- AWS: `aws kms cancel-key-deletion --key-id <old-key-id>` then `aws kms enable-key --key-id <old-key-id>` within the pending window; revert alias with `update-alias`
- Azure: re-enable an old version with `set-attributes --enabled true`; deleted keys recover with `az keyvault key recover` while soft delete retention lasts

## Evidence to keep
- Rotation status export per key (monthly, for KMS.4 / DP-6 evidence)
- Key policy / RBAC before and after
- Re-encryption job reports and completion counts
- Consumer inventory used for impact analysis
