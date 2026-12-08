<p align="center">
  <img src="docs/header.png" width="100%" alt="Security Field Manual: Handbooks, templates and runbooks for 14 cloud and security roles, mapped to 8 zones. 14 roles; 84 templates; 59 runbooks">
</p>

**Handbooks, cheat sheets, templates and runbooks for 14 cloud and security roles, all mapped to the same 8 security zones.** Written to be usable at 2 a.m. during an incident: 84 templates with worked examples, and 59 runbooks with exact commands, verification and rollback.

**Website:** https://saivignesh-1177.github.io/field-manual/ (works offline once loaded, search with `Ctrl+K`)

| | |
|---|---|
| Roles | 14 |
| Templates | 84, each with a worked example and a "done when" checklist |
| Runbooks | 59, each with trigger, exact commands, verification, rollback and evidence to keep |
| Spreadsheets | 7, with live formulas (risk register, POA&M, access review, vulnerability SLA tracker, RACI, ATT&CK coverage, control crosswalk) |
| Word templates | 27 |
| PDF cheat sheets | 14 roles, A4 and US Letter |

## Roles

| Group | Roles |
|---|---|
| Cloud and AI security | [Cloud Security Engineer](roles/cloud-security-engineer/), [AI Security Engineer](roles/ai-security-engineer/), [Security Engineer (AppSec)](roles/security-engineer/) |
| Infrastructure | [Cloud Engineer](roles/cloud-engineer/), [DevOps Engineer](roles/devops-engineer/), [Site Reliability Engineer](roles/site-reliability-engineer/), [Kubernetes Platform Engineer](roles/kubernetes-platform-engineer/) |
| Governance and identity | [GRC Analyst](roles/grc-analyst/), [Information Security Analyst](roles/information-security-analyst/), [IAM Engineer](roles/iam-engineer/) |
| Detection and response | [Detection Engineer](roles/detection-engineer/), [SOC Analyst](roles/soc-analyst/), [Incident Responder](roles/incident-responder/), [Vulnerability Management Engineer](roles/vulnerability-management-engineer/) |

Every role folder has the same shape:

```
roles/<role>/
  README.md      handbook: zone-by-zone duties, cadence, 30/60/90 plan, metrics with formulas, RACI, failure modes, junior/mid/senior
  cheatsheet.md  one dense page of commands, queries and decisions
  templates/     fill-in templates with a worked example
  runbooks/      step-by-step procedures
```

[`shared/`](shared/) holds what every role uses: postmortem, threat model, RACI, change request, security exception, decision record,
tabletop exercise kit, on-call handoff, KPI/KRI dashboard, executive risk brief, and the [zone ownership map](shared/zones.md).

## The 8 zones

Identity, Network, Data, Workload, Detection & Response, Governance, Delivery, AI Systems. The [zone map](shared/zones.md) shows who
owns, contributes to, or is informed in each one, so a handoff never falls between two teams.

## How I kept it accurate

- Every command, query, API version and control ID that a writer was not sure about went into a review queue
  ([review/QUEUE.md](review/QUEUE.md)). Each one was checked against official documentation and fixed, replaced or removed.
  Results and source links are in [review/REVIEW_REPORT.md](review/REVIEW_REPORT.md).
- The review also fixed 111 problems outside the queue, for example KQL comparing a string column to a number, an AWS CLI page size over the API limit,
  and destructive steps that had no dry run.
- Destructive commands carry ⚠️ and show the read-only or dry-run form first.
- Numbers that are my own defaults (sample sizes, SLA days, thresholds) are labelled "suggested default, tune to your environment".
  Numbers set by a regulation are cited instead.
- Framework text (NIST, ISO, PCI, CIS, OWASP, MITRE) is never copied. Controls are cited by ID with a link to the official source.
- CI rebuilds everything from the Markdown, checks links, and blocks em dashes and filler words ([tools/lint.py](tools/lint.py)).

Some items still need a hands-on check in a live tenant; they are listed at the end of the review report.

## Build it yourself

```bash
python -m venv tools/.venv && tools/.venv/bin/pip install -r tools/requirements.txt   # Windows: tools\.venv\Scripts\pip
python tools/build_all.py        # site/, dist/xlsx, dist/docx, dist/pdf
python tools/check_links.py      # add --external to check outside links
```

## Contributing

Corrections are welcome. Open an issue with the file, the line, and a link to the official source that shows the right form.
House style is in [STYLE.md](STYLE.md).

## License

Content (Markdown, templates, generated documents): [CC BY 4.0](LICENSE). Code in `tools/` and the workflow: [Apache-2.0](LICENSE-CODE).
