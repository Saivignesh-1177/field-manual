# Runbook: certificate expiry (imminent or expired)

Purpose: find every place a certificate is used, renew or replace it before (or right after) it expires, and close the gap that let it get this close.

Use when: an expiry alert fires (60/30/7 days), clients report TLS errors, or a scan shows a certificate inside 14 days of `NotAfter`.

## Trigger

- Monitoring alert on certificate expiry, or
- Browser/client error like `certificate has expired`, `CERT_DATE_INVALID`, `x509: certificate has expired or is not yet valid`.

## Preconditions

- Know the hostname(s) and where TLS terminates (load balancer, App Gateway, Front Door, API gateway, ingress controller, VM).
- Access to the certificate store (ACM, Key Vault, Certificate Manager, Kubernetes secrets) and to the CA/ACME account.

## Steps

### 1. Confirm what is actually served

```bash
echo | openssl s_client -connect <host>:443 -servername <host> 2>/dev/null | openssl x509 -noout -subject -issuer -enddate -ext subjectAltName
```

Check every endpoint behind the name (each region, each load balancer IP) if there is more than one.

### 2. Find the certificate in the store

```bash
aws acm list-certificates --query "CertificateSummaryList[?DomainName=='<host>'].[CertificateArn,NotAfter,RenewalEligibility]" --output table
aws acm describe-certificate --certificate-arn <arn> --query 'Certificate.[Status,Type,RenewalSummary.RenewalStatus,InUseBy]'
az keyvault certificate show --vault-name <kv> -n <cert> --query "{expires:attributes.expires,issuer:policy.issuerParameters.name,autoRenew:policy.lifetimeActions}"
gcloud certificate-manager certificates list --format="table(name,expireTime,managed.state)"
gcloud compute ssl-certificates list --format="table(name,type,expireTime)"
kubectl get certificates -A                                  # cert-manager
kubectl get secret <tls-secret> -n <ns> -o jsonpath='{.data.tls\.crt}' | base64 -d | openssl x509 -noout -enddate
```

### 3. Decide the path

| Situation | Path |
|---|---|
| ACM-issued, `RenewalStatus` pending/failed | Fix DNS validation record (CNAME missing or changed), ACM retries automatically |
| ACM imported cert | You must re-import; ACM does not renew imported certs |
| Key Vault with integrated CA (DigiCert/GlobalSign) | Check lifetime action; trigger renewal by creating a new version |
| Key Vault self-managed / unknown issuer | Generate CSR from Key Vault, get it signed, merge |
| GCP Google-managed | Check DNS authorisation / load balancer DNS points to it; state should become ACTIVE |
| cert-manager | Check `Certificate`, `CertificateRequest`, `Order`, `Challenge` objects for the failing step |
| Cert on a VM or appliance | Manual renewal, then plan to move it behind a managed service |

### 4. Renew

```bash
# Key Vault: new version of a CA-integrated cert using its existing policy (export, drop read-only fields, review, then create)
az keyvault certificate show --vault-name <kv> -n <cert> --query policy -o json | jq 'del(.id, .attributes)' > policy.json
az keyvault certificate create --vault-name <kv> -n <cert> -p @policy.json
# ACM: re-import an externally issued cert into the same ARN (keeps attachments)
aws acm import-certificate --certificate-arn <arn> --certificate fileb://cert.pem --private-key fileb://key.pem --certificate-chain fileb://chain.pem
# cert-manager: force a re-issue (needs the cmctl CLI)
cmctl renew <certificate-name> -n <ns>
```

Private key handling: generate keys inside Key Vault / HSM or on the host that uses them. Do not email or paste keys into tickets. If a key has been exposed, revoke and re-key, do not just renew.

### 5. Make sure consumers pick up the new cert

- App Gateway / Front Door referencing a Key Vault secret without a version picks up new versions on its polling interval (hours). For an emergency, re-save the listener certificate reference.
- ACM attachments update automatically for ACM-managed and re-imported certs.
- Kubernetes ingress controllers reload on secret change; check controller logs.
- VMs / appliances: service restart may be required.

### 6. Post-fix

- Add the certificate to the inventory with owner and renewal method.
- Alerts at 60 / 30 / 7 days: AWS Config rule `acm-certificate-expiration-check`, Azure Key Vault `CertificateNearExpiry` Event Grid event, GCP Cloud Monitoring on certificate expiry or a scheduled scan.
- Plan a move to automated renewal (ACM-managed, Key Vault with integrated CA, Google-managed, cert-manager with ACME).
- Public CA certificate lifetimes are shrinking under CA/Browser Forum rules (stepping down toward 47 days by 2029). Manual renewal will not scale; treat any manual cert as tech debt.

## Verification

- [ ] `openssl s_client` on every endpoint shows the new `notAfter`
- [ ] Chain complete (no missing intermediate) and SANs match
- [ ] Clients that pin certificates or CAs (mobile apps, partners) confirmed working

## Rollback

If the new cert breaks clients (wrong chain, missing SAN): re-point to the previous version (Key Vault version ID, ACM previous import if still valid). An expired previous cert is not a rollback option; fix forward.

## Evidence to keep

- Before/after `openssl` output
- Store version IDs / ARNs
- Root cause (why automation did not renew or why there was no alert)

Controls: NIST 800-53 SC-12, SC-17 (PKI certificates), SC-8, CM-8.
