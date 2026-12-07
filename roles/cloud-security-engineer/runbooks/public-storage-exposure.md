# Runbook: public storage exposure (Azure Blob, AWS S3)

Contain, scope and close a storage container or bucket that is readable (or writable) from the internet.
Use when: CSPM, Access Analyzer, a researcher report, or a SOC alert says a blob container or S3 bucket is public.

ATT&CK: T1530 (Data from Cloud Storage), T1619 (Cloud Storage Object Discovery). Controls: NIST AC-3, AC-21, SC-7, IR-4; AWS FSBP S3.1, S3.2, S3.3, S3.8; MCSB NS-2, DP-2.

## Trigger
- Security Hub S3.2 / S3.3 / S3.8, Access Analyzer external access finding with principal `*`
- Defender for Cloud recommendation on anonymous blob access, or Defender for Storage alert on anonymous access / unusual extraction
- External report (bug bounty, researcher, customer)

## Preconditions
- Roles: Azure `Storage Account Contributor` on the account (or PIM eligible); AWS role with `s3:GetBucket*`, `s3:PutBucketPublicAccessBlock`, `s3:PutBucketPolicy`
- Incident ticket open, SOC informed, severity set using the table below
- Do NOT delete the bucket, container or objects: they are evidence

| Contents | Access | Severity |
|---|---|---|
| Confidential / restricted / personal data | Read or list | Critical |
| Any data | Write or delete | Critical |
| Internal data | Read | High |
| Data intended to be public | Read | Low: confirm intent, close |

## Steps

### 1. Confirm the exposure (5 min)
Azure:
```bash
az storage account show -n <account> -g <rg> --query "{publicBlob:allowBlobPublicAccess,net:publicNetworkAccess,sharedKey:allowSharedKeyAccess,id:id}"
az storage container list --account-name <account> --auth-mode login --query "[].{name:name,access:properties.publicAccess}" -o table
curl -s -o /dev/null -w "%{http_code}\n" "https://<account>.blob.core.windows.net/<container>?restype=container&comp=list"   # 200 = anonymous list works
```
AWS:
```bash
aws s3api get-bucket-policy-status --bucket <bucket>
aws s3api get-public-access-block --bucket <bucket>
aws s3control get-public-access-block --account-id <account-id>
aws s3api get-bucket-acl --bucket <bucket>
aws s3api get-bucket-policy --bucket <bucket> --query Policy --output text > evidence/<bucket>-policy-before.json
curl -s -o /dev/null -w "%{http_code}\n" "https://<bucket>.s3.<region>.amazonaws.com/"           # 200 = anonymous list works
```
Also check for SAS tokens or presigned URLs in the report: those bypass "public" settings and are handled in step 4.

### 2. Capture state before change
Save every output above into `evidence/` with UTC timestamp. Record who owns the resource (tags) and whether public access was intended (static site, public dataset).

### 3. Contain
Dry-run form is the read commands in step 1. Then:

Azure (account level blocks every container at once):
```bash
# ⚠️ stops all anonymous access on this account
az storage account update -n <account> -g <rg> --allow-blob-public-access false
```
If exposure came through network rules rather than anonymous access, also restrict network:
```bash
# ⚠️ cuts off public network callers; check private endpoints exist first
az storage account update -n <account> -g <rg> --public-network-access Disabled
```
AWS:
```bash
# ⚠️ blocks public ACLs and policies on this bucket
aws s3api put-public-access-block --bucket <bucket> --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
```
If the account-level block was off, set it too after checking no intended public buckets exist in that account:
```bash
# ⚠️ account wide
aws s3control put-public-access-block --account-id <account-id> --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
```

### 4. Kill other access paths
| Path | Action |
|---|---|
| Azure account keys (shared key, service SAS signed by key) | ⚠️ `az storage account keys renew -n <account> -g <rg> --key primary` then `--key secondary`; update consumers from Key Vault first |
| Azure user delegation SAS | ⚠️ `az storage account revoke-delegation-keys -n <account> -g <rg>` |
| Azure stored access policy SAS | Delete or shorten the policy on the container |
| AWS presigned URL | Valid until expiry or until the signing credential is revoked; deactivate the signer's key if leaked |
| Cross-account bucket policy grants | Remove statement after confirming with owner |

### 5. Scope: was data accessed?
Azure (needs diagnostic settings; if they were off, record that as a finding):
```kql
StorageBlobLogs
| where TimeGenerated between (datetime(<exposure-start>) .. now())
| where AccountName == "<account>" and AuthenticationType == "Anonymous"
| summarize reads=countif(OperationName == "GetBlob"), lists=countif(OperationName == "ListBlobs"), firstSeen=min(TimeGenerated), lastSeen=max(TimeGenerated) by CallerIpAddress, UserAgentHeader
| order by reads desc
```
AWS: CloudTrail management events do not show object reads. You need S3 data events or server access logs:
```bash
aws s3api get-bucket-logging --bucket <bucket>
aws cloudtrail get-event-selectors --trail-name <org-trail>
```
```kql
AWSCloudTrail
| where EventSource == "s3.amazonaws.com" and EventName in ("GetObject","ListObjects","ListObjectsV2")
| where RequestParameters has "<bucket>"
| extend anonymous = UserIdentityAccountId == "anonymous"      // unauthenticated requests log accountId "anonymous"
| summarize calls=count() by anonymous, UserIdentityAccountId, SourceIpAddress, UserAgent, EventName
```
Review both anonymous calls and calls from account IDs that are not yours.
If no data-plane logs exist, assume all objects were read for the exposure window and say so in the report.

### 6. Establish the exposure window
Find when it became public:
```kql
AzureActivity
| where _ResourceId has "<account>" and OperationNameValue =~ "MICROSOFT.STORAGE/STORAGEACCOUNTS/WRITE"
| project TimeGenerated, Caller, Properties
```
```bash
aws cloudtrail lookup-events --lookup-attributes AttributeKey=ResourceName,AttributeValue=<bucket> --start-time <yyyy-mm-ddT00:00:00Z> --query "Events[?EventName=='PutBucketPolicy' || EventName=='PutBucketAcl' || EventName=='PutBucketPublicAccessBlock' || EventName=='DeleteBucketPublicAccessBlock'].[EventTime,EventName,Username]" --output table
```
CloudTrail event history covers 90 days; older needs the org trail in S3 or SIEM.

### 7. Notify
If personal or customer data was readable, hand to privacy / legal with: data types, record counts, window, access evidence. Regulatory clocks (for example GDPR 72 hours) start at awareness, so do this the same day.

## Verification
- Anonymous `curl` from step 1 now returns 403 / 409 (Azure `PublicAccessNotPermitted`) or 403 (S3)
- `get-bucket-policy-status` shows `IsPublic: false`; Access Analyzer finding moves to resolved after rescan
- Defender / Security Hub finding passes on next evaluation
- Intended consumers still work (check with owner)

## Rollback
If containment broke an approved public use:
- Azure: `az storage account update -n <account> -g <rg> --allow-blob-public-access true` and set only the intended container's access level; prefer moving to Front Door with private origin
- AWS: remove the bucket-level block only for that bucket after an exception is approved; prefer CloudFront with origin access control
Document the rollback in the ticket and raise an [exception request](../templates/exception-request.md).

## Prevent recurrence
- Azure Policy deny on `allowBlobPublicAccess` at management group scope
- S3 account-level BPA in every account at vending time; SCP denying `s3:PutAccountPublicAccessBlock` except platform admin role
- Diagnostic settings for storage logs required by policy (DeployIfNotExists)

## Evidence to keep
- Before / after config exports with timestamps
- Access log query results and the exact query text
- Timeline: became public, detected, contained, verified
- Who approved containment and any rollback
- Notification decision and its basis
