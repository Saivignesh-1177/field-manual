---
template: iac-module-standard
owner: <devops-platform-team>
version: 1.0
review_date: <yyyy-mm-dd>
---

# IaC module standard (Terraform / OpenTofu)

Purpose: rules for shared infrastructure modules so they are safe by default, versioned, testable and easy to consume.

Use when: writing a new module, reviewing a module PR, or deciding whether a team's module can enter the internal registry.

> Instructions: modules encode the secure default. A consumer should have to opt out of security explicitly, in a way that shows in review. Each rule below has an ID for PR comments.

## 1. Layout

```text
terraform-<provider>-<name>/
  main.tf  variables.tf  outputs.tf  versions.tf  README.md  CHANGELOG.md
  examples/basic/   examples/complete/
  tests/            # terraform test files (*.tftest.hcl)
```

## 2. Rules

| ID | Rule | Why |
|---|---|---|
| MOD-01 | `versions.tf` sets `required_version` and `required_providers` with a lower and upper bound (`>= 5.40, < 7.0`) | predictable upgrades |
| MOD-02 | Module never configures a `provider` block; consumer passes providers | reuse across accounts/regions |
| MOD-03 | Every variable has `type`, `description`; validation blocks for enums, CIDRs, names | catch mistakes at plan |
| MOD-04 | Secure defaults: encryption on, public access off, logging on, TLS 1.2+ minimum, deletion protection on for stateful resources | safe by default |
| MOD-05 | Opting out of a secure default needs an explicitly named variable (e.g. `allow_public_access = false` default) | visible in review |
| MOD-06 | No secrets in variables with defaults; secret inputs marked `sensitive = true`; prefer passing secret references (ARN, Key Vault ID) | keep secrets out of state/plan output |
| MOD-07 | Required tags/labels variable merged into every taggable resource | tag policy compliance |
| MOD-08 | Outputs expose IDs and ARNs, not secrets; sensitive outputs marked | state hygiene |
| MOD-09 | Use `moved {}` blocks for refactors; never require consumers to run `state mv` | non-breaking refactors |
| MOD-10 | Semantic versioning; breaking change = major bump with upgrade notes in CHANGELOG | consumer trust |
| MOD-11 | Consumers pin exact or `~>` minor version from the internal registry or git tag (`?ref=v1.4.2`) | reproducible plans |
| MOD-12 | CI: `fmt -check`, `validate`, tflint, Checkov/Trivy config, `terraform test` | quality gate |
| MOD-13 | Examples deploy in a sandbox account in CI on release tags, then destroy | proves it works |
| MOD-14 | README generated (terraform-docs) with inputs/outputs table and a security section listing defaults | discoverability |
| MOD-15 | IAM inside modules: least privilege, no `*` actions on `*` resources; wildcard needs comment and review | AC-6 |

## 3. Security defaults by resource (starter list)

*Numbers below are suggested defaults, tune to your environment.*

| Resource | Default |
|---|---|
| S3 / Blob / GCS bucket | block public access, versioning on, encryption (KMS where required), access logging, TLS-only policy |
| Databases | no public endpoint, encryption, backups ≥ 7 days, deletion protection, IAM/Entra auth where supported |
| Key vaults / KMS | purge protection on, soft delete, rotation where supported, RBAC mode |
| VMs | no public IP, IMDSv2 required (AWS), encrypted disks, managed identity |
| Load balancers | HTTPS only, TLS policy pinned, access logs on, WAF association variable |
| Networks | flow logs on, no default 0.0.0.0/0 ingress |

## 4. Review checklist

- [ ] Rules MOD-01 to MOD-15 met or exception noted
- [ ] `terraform test` covers secure defaults (assert public access off)
- [ ] CHANGELOG entry and version bump correct
- [ ] Example plan output attached

---

## Worked example (fictional)

Module `terraform-aws-private-bucket` v2.0.0.

```hcl
variable "name" {
  type        = string
  description = "Bucket name. Lower case, 3 to 63 chars."
  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$", var.name))
    error_message = "Bucket name must be 3 to 63 lower-case letters, digits, dots or hyphens."
  }
}

variable "kms_key_arn" {
  type        = string
  description = "CMK for SSE-KMS. Required for confidential/restricted data."
  default     = null
}

variable "object_lock_days" {
  type        = number
  description = "Governance-mode Object Lock retention. 0 disables."
  default     = 0
}

variable "tags" {
  type        = map(string)
  description = "Required tags: owner, cost-centre, environment, data-class."
  validation {
    condition     = alltrue([for k in ["owner", "cost-centre", "environment", "data-class"] : contains(keys(var.tags), k)])
    error_message = "tags must include owner, cost-centre, environment, data-class."
  }
}
```

Test asserting the secure default:

```hcl
# tests/defaults.tftest.hcl
run "public_access_blocked" {
  command = plan
  variables {
    name = "example-bucket-test"
    tags = { "owner" = "team-a", "cost-centre" = "CC-1", "environment" = "nonprod", "data-class" = "internal" }
  }
  assert {
    condition     = aws_s3_bucket_public_access_block.this.block_public_acls == true && aws_s3_bucket_public_access_block.this.restrict_public_buckets == true
    error_message = "Public access must be blocked by default."
  }
}
```

v2.0.0 CHANGELOG: "BREAKING: `tags` now requires the four mandatory keys. `moved` blocks included for `aws_s3_bucket_versioning` rename; no state commands needed."

## Done when

- [ ] Module published to internal registry with tag
- [ ] CI green, including `terraform test` and policy scan
- [ ] README security section lists every secure default and how to opt out
- [ ] At least one consumer migrated and planned cleanly

Controls: NIST 800-53 CM-2 (baseline config), CM-6, CM-7, SA-8 (secure engineering), SA-10, AC-6. CIS benchmarks for the relevant provider map onto section 3 defaults.
