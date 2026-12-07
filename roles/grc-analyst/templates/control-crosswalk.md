---
template: control-crosswalk
owner: <GRC lead role>
version: 1.0
frameworks: NIST SP 800-53 Rev. 5 | ISO/IEC 27001:2022 Annex A | AICPA TSC 2017 (rev. 2022 points of focus) | HIPAA Security Rule 45 CFR 164 Subpart C | PCI DSS v4.0.1
last_reviewed: <YYYY-MM-DD>
next_review: <YYYY-MM-DD, and on any framework revision>
classification: Internal
---

# Control Crosswalk

Purpose: map one internal control objective to the matching IDs in five frameworks, so one control and one piece of evidence can serve several audits.
Use when: building a control library, planning a multi-framework audit year, scoping a gap assessment, or answering "which of our controls covers <framework ID>?".

> This table lists IDs only. Read each requirement in the official source before claiming coverage; a mapping means "addresses the same objective", not "identical wording" and not "automatically compliant". Mappings are many-to-many and partial matches are marked "(partial)". "n/a" means no direct requirement in that framework; the topic may still be covered indirectly through risk analysis.
>
> Sources: NIST SP 800-53 Rev. 5 https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final · ISO/IEC 27001:2022 https://www.iso.org/standard/27001 · AICPA TSC https://www.aicpa-cima.com/resources/download/2017-trust-services-criteria-with-revised-points-of-focus-2022 · HIPAA Security Rule https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-C/part-164/subpart-C · PCI DSS https://www.pcisecuritystandards.org/document_library/
>
> Version notes: PCI DSS v4.0.1 requirements that were future-dated became mandatory on 2025-03-31. HIPAA status as of 2026-12-07 (checked against the Federal Register and the Unified Agenda, RIN 0945-AA22): the HIPAA Security Rule in force is 45 CFR Part 164 Subpart C as currently codified. The January 2025 proposed rule "HIPAA Security Rule To Strengthen the Cybersecurity of Electronic Protected Health Information" (NPRM, 90 FR 898, 2025-01-06) has not been published as a final rule; the Unified Agenda lists it as a long-term action with final action targeted for 07/2027. All HIPAA citations in this folder are to the current rule. Re-check before relying on them. Update this file when a final rule is published.

## How to use

1. Give each internal control an ID (for example IAM-05) and attach it to one row below (or several).
2. Write the test procedure once ([control-test-procedure.md](control-test-procedure.md)), using the strictest parameter across mapped frameworks (for example the shortest review interval).
3. Collect evidence once, tagged with every framework ID in the row.
4. When a framework changes, update the column, then re-check every internal control attached to changed rows.

## Crosswalk

### Governance

| # | Control objective | NIST 800-53 r5 | ISO 27001:2022 Annex A | SOC 2 TSC | HIPAA Security Rule | PCI DSS 4.0.1 |
|---|---|---|---|---|---|---|
| G1 | Security policy set approved, published, reviewed at set interval | PM-1, PL-1 and the -1 control of each family | 5.1 | CC5.3, CC2.2 | 164.316(a), 164.316(b)(2)(iii) | 12.1.1, 12.1.2 |
| G2 | Security roles and responsibilities assigned, senior accountability | PM-2, PS-9 | 5.2, 5.4 | CC1.3 | 164.308(a)(2) | 12.1.3, 12.4.1 (service providers only) |
| G3 | Segregation of duties | AC-5 | 5.3 | CC5.1 | n/a | 6.5.4 (partial, prod vs pre-prod) |
| G4 | Risk assessment performed and kept current | RA-3, PM-9 | Clause 6.1.2, 8.2 (main body, not Annex A) | CC3.1, CC3.2 | 164.308(a)(1)(ii)(A) | 12.3.1 (targeted risk analysis) |
| G5 | Risk treatment and response decided and tracked | RA-7, PM-9 | Clause 6.1.3, 8.3 | CC3.2, CC5.1 | 164.308(a)(1)(ii)(B) | 12.3.1 (partial) |
| G6 | Change in business or environment triggers risk review | RA-3, CM-4 | Clause 6.3, 8.2 | CC3.4 | 164.308(a)(8) | 12.5.2 (partial, scope after significant change) |
| G7 | Control monitoring and independent review | CA-2, CA-7 | 5.35, 5.36 | CC4.1 | 164.308(a)(8) | 12.4.2 (service providers only) |
| G8 | Deficiencies tracked to remediation (POA&M) | CA-5, PM-4 | Clause 10.2 | CC4.2 | 164.308(a)(1)(ii)(B) | n/a |
| G9 | Legal, regulatory and contractual requirements identified | PL-2 (partial, see note), SA-9 for contracts | 5.31 | CC2.3 (partial) | 164.316(a) (partial) | n/a (12.4.1 assigns executive responsibility for the PCI DSS compliance programme, service providers only; it does not require identifying legal obligations) |
| G10 | Contact with authorities, regulator and breach notification | IR-6 | 5.5 | CC2.3, CC7.4 | 164.308(a)(6)(ii) (breach notification itself is in 164.400-414) | 12.10.1 |
| G11 | Threat intelligence used | PM-16, SI-5 | 5.7 | CC7.1 (partial) | n/a | 6.3.1 |
| G12 | Security in projects and new systems | SA-3, PL-8 | 5.8 | CC3.4 (partial) | n/a | 6.2.1 |
| G13 | Information asset inventory | CM-8 | 5.9 | CC6.1 | 164.310(d)(2)(iii) (partial, hardware and media) | 12.5.1 |
| G14 | Data classification and labelling | RA-2 | 5.12, 5.13 | C1.1 | n/a | 9.4.2 (media) |
| G15 | Acceptable use rules | PL-4 | 5.10 | CC2.2 (partial) | 164.310(b) | 12.2.1 |
| G16 | Personnel screening | PS-3 | 6.1 | CC1.4 | 164.308(a)(3)(ii)(B) | 12.7.1 |
| G17 | Terms of employment and confidentiality agreements | PS-6 | 6.2, 6.6 | CC1.1 (partial) | n/a | n/a |
| G18 | Security awareness and training | AT-2, AT-3 | 6.3 | CC1.4, CC2.2 | 164.308(a)(5)(i), 164.308(a)(5)(ii)(A) | 12.6.1, 12.6.2, 12.6.3 |
| G19 | Disciplinary or sanctions process | PS-8 | 6.4 | CC1.5 | 164.308(a)(1)(ii)(C) | n/a |
| G20 | Third-party risk: assessment before onboarding and periodic review | SA-9, SR-6 | 5.19, 5.22 | CC9.2 | 164.308(b)(1) | 12.8.1, 12.8.3, 12.8.4 |
| G21 | Security clauses in supplier contracts | SA-4, SA-9 | 5.20 | CC9.2 | 164.308(b)(1), 164.314(a) | 12.8.2, 12.8.5 |
| G22 | ICT and software supply chain | SR-3, SR-4 | 5.21 | CC9.2 | n/a | 6.3.2 |
| G23 | Use of cloud services governed | SA-9 | 5.23 | CC9.2 | 164.308(b)(1) | 12.8.1 |
| G24 | Documentation retained and available | PL-2 (partial, see note); AU-11 for logs | 5.33, 5.37 | CC2.1 (partial) | 164.316(b)(1), 164.316(b)(2)(i), 164.316(b)(2)(ii) | 12.1.1 (partial) |
| G25 | Privacy and personal data protection | PT-1 to PT-8 | 5.34 | P1.1 to P8.1 (Privacy criteria) | Privacy Rule is separate (164 Subpart E); n/a here | n/a |

### Identity

| # | Control objective | NIST 800-53 r5 | ISO 27001:2022 Annex A | SOC 2 TSC | HIPAA Security Rule | PCI DSS 4.0.1 |
|---|---|---|---|---|---|---|
| I1 | Access control policy | AC-1 | 5.15 | CC6.1, CC5.3 | 164.308(a)(4)(i), 164.312(a)(1) | 7.1.1, 8.1.1 |
| I2 | Unique user identification | IA-2, IA-4 | 5.16 | CC6.1 | 164.312(a)(2)(i) | 8.2.1, 8.2.2 |
| I3 | Access provisioning with approval | AC-2 | 5.16, 5.18 | CC6.2 | 164.308(a)(4)(ii)(B), 164.308(a)(4)(ii)(C) | 7.2.1, 7.2.2, 7.2.3, 8.2.4 |
| I4 | Timely removal on termination | AC-2, PS-4 | 5.18, 6.5, 5.11 | CC6.2 | 164.308(a)(3)(ii)(C) | 8.2.5 |
| I5 | Access change on transfer | AC-2, PS-5 | 5.18, 6.5 | CC6.3 | 164.308(a)(4)(ii)(C) | 7.2.2 (partial) |
| I6 | Periodic access review | AC-2 | 5.18 | CC6.2, CC6.3 | 164.308(a)(4)(ii)(C) | 7.2.4, 7.2.5.1 |
| I7 | Least privilege, privileged access restricted | AC-6, AC-6(5) | 8.2, 8.3 | CC6.3 | 164.308(a)(4)(ii)(B) | 7.2.1, 7.2.2 |
| I8 | Authentication and credential management | IA-5 | 5.17 | CC6.1 | 164.308(a)(5)(ii)(D) | 8.3.1, 8.3.6 |
| I9 | Multi-factor authentication | IA-2(1), IA-2(2) | 8.5 | CC6.1 | 164.312(d) | 8.4.1, 8.4.2, 8.4.3 |
| I10 | Inactive accounts disabled | AC-2(3) | 5.18 | CC6.2 | n/a | 8.2.6 |
| I11 | Session timeout or automatic logoff | AC-11, AC-12 | 8.5 (partial) | n/a | 164.312(a)(2)(iii) | 8.2.8 |
| I12 | Emergency (break-glass) access | AC-2(2) | 8.2 (partial) | CC6.1 (partial) | 164.312(a)(2)(ii) | n/a |
| I13 | System and service accounts managed | AC-2, IA-4 | 5.16 | CC6.1 | n/a | 7.2.5, 8.6.1, 8.6.2, 8.6.3 |
| I14 | Remote access secured | AC-17 | 6.7 | CC6.6 | n/a | 8.4.3 |
| I15 | Access to source code restricted | AC-3, CM-5 | 8.4 | CC8.1 (partial) | n/a | 6.5.4 (partial) |
| I16 | Login monitoring | AC-7, AU-6 | 8.16 | CC7.2 | 164.308(a)(5)(ii)(C) | 8.3.4 (lockout), 10.2.1.4 |

### Network

| # | Control objective | NIST 800-53 r5 | ISO 27001:2022 Annex A | SOC 2 TSC | HIPAA Security Rule | PCI DSS 4.0.1 |
|---|---|---|---|---|---|---|
| N1 | Boundary protection and network security controls | SC-7 | 8.20, 8.21 | CC6.6 | n/a | 1.2.1, 1.3.1, 1.3.2, 1.4.1 |
| N2 | Network segmentation | SC-7 | 8.22 | CC6.6 | n/a | 1.3.1, 11.4.5 (segmentation testing) |
| N3 | Network rule review | SC-7, CM-6 | 8.20 | CC6.6 | n/a | 1.2.7 |
| N4 | Encryption in transit | SC-8, SC-8(1) | 8.24 | CC6.7 | 164.312(e)(1), 164.312(e)(2)(ii) | 4.2.1 |
| N5 | Web filtering | SC-7 (partial) | 8.23 | CC6.8 (partial) | n/a | n/a |
| N6 | Network diagram and data flows maintained | PL-2, CM-8 | 8.20 (partial) | CC2.1 (partial) | n/a | 1.2.3, 1.2.4 |

### Data

| # | Control objective | NIST 800-53 r5 | ISO 27001:2022 Annex A | SOC 2 TSC | HIPAA Security Rule | PCI DSS 4.0.1 |
|---|---|---|---|---|---|---|
| D1 | Encryption of data at rest | SC-28, SC-28(1) | 8.24 | CC6.1 | 164.312(a)(2)(iv) | 3.5.1 |
| D2 | Cryptographic key management | SC-12, SC-13 | 8.24 | CC6.1 | 164.312(a)(2)(iv) (partial) | 3.6.1, 3.7.1 to 3.7.9 |
| D3 | Data retention and deletion | SI-12, MP-6 | 8.10 | C1.2 | 164.310(d)(2)(i) | 3.2.1 |
| D4 | Media and equipment disposal | MP-6 | 7.10, 7.14 | CC6.5, C1.2 | 164.310(d)(2)(i), 164.310(d)(2)(ii) | 9.4.6, 9.4.7 |
| D5 | Data masking | SC-28 (partial), SI-19 | 8.11 | C1.1 (partial) | n/a | 3.4.1 (PAN display) |
| D6 | Data leakage prevention | SC-7(10), AC-4 | 8.12 | CC6.7 | n/a | n/a |
| D7 | Information transfer rules | AC-4, SC-8 | 5.14 | CC6.7 | 164.312(e)(1) | 4.2.2 (end-user messaging) |
| D8 | Backup | CP-9 | 8.13 | A1.2 | 164.308(a)(7)(ii)(A), 164.310(d)(2)(iv) | n/a |
| D9 | Data integrity protection | SI-7 | 8.9, 8.16 (partial, see note) | PI1.2, PI1.3 (Processing Integrity criteria) | 164.312(c)(1), 164.312(c)(2), 164.312(e)(2)(i) | 11.5.2 (change detection) |
| D10 | Test data protected | SA-3(2) | 8.33 | C1.1 (partial) | n/a | 6.5.5 |

### Workload

| # | Control objective | NIST 800-53 r5 | ISO 27001:2022 Annex A | SOC 2 TSC | HIPAA Security Rule | PCI DSS 4.0.1 |
|---|---|---|---|---|---|---|
| W1 | Secure configuration baseline | CM-2, CM-6, CM-7 | 8.9 | CC7.1 | n/a | 2.2.1, 2.2.2 |
| W2 | Vulnerability scanning | RA-5 | 8.8 | CC7.1 | n/a (via 164.308(a)(1)(ii)(A)) | 11.3.1, 11.3.2 |
| W3 | Patching within SLA | SI-2 | 8.8 | CC7.1 | n/a (via 164.308(a)(1)(ii)(B)) | 6.3.3 |
| W4 | Malware protection | SI-3 | 8.7 | CC6.8 | 164.308(a)(5)(ii)(B) | 5.2.1, 5.2.2, 5.3.1 |
| W5 | Anti-phishing mechanisms | SI-8 | 8.7 (partial) | CC6.8 | 164.308(a)(5)(ii)(B) (partial) | 5.4.1 |
| W6 | Endpoint device protection | AC-19, CM-6 | 8.1 | CC6.1 (partial) | 164.310(c) | n/a |
| W7 | Software installation restricted | CM-11 | 8.19 | CC6.8 | n/a | n/a |
| W8 | Capacity planning | CP-2(2) | 8.6 | A1.1 | n/a | n/a |
| W9 | Redundancy | CP-7, SC-36 (partial) | 8.14 | A1.2 | 164.308(a)(7)(ii)(B) (partial) | n/a |
| W10 | Penetration testing | CA-8 | 8.8 (partial) | CC4.1 | 164.308(a)(8) (partial) | 11.4.1, 11.4.3 |

### Detection & Response

| # | Control objective | NIST 800-53 r5 | ISO 27001:2022 Annex A | SOC 2 TSC | HIPAA Security Rule | PCI DSS 4.0.1 |
|---|---|---|---|---|---|---|
| R1 | Audit logging of security events | AU-2, AU-3, AU-12 | 8.15 | CC7.2 | 164.312(b) | 10.2.1, 10.2.2 |
| R2 | Log protection | AU-9 | 8.15 | CC7.2 (partial) | 164.312(b) (partial) | 10.3.1 to 10.3.4 |
| R3 | Log review and security monitoring | AU-6, SI-4 | 8.16 | CC7.2, CC7.3 | 164.308(a)(1)(ii)(D) | 10.4.1, 10.4.1.1 |
| R4 | Log retention | AU-11 | 8.15 | CC7.2 (partial) | n/a (set by policy) | 10.5.1 |
| R5 | Clock synchronisation | AU-8 | 8.17 | n/a | n/a | 10.6.1, 10.6.2, 10.6.3 |
| R6 | Security control failure detection | SI-4, AU-5 | 8.16 | CC7.2 | n/a | 10.7.2, 10.7.3 |
| R7 | Incident response plan | IR-1, IR-8 | 5.24 | CC7.3, CC7.4 | 164.308(a)(6)(i) | 12.10.1 |
| R8 | Event assessment and incident handling | IR-4, IR-5 | 5.25, 5.26 | CC7.3, CC7.4 | 164.308(a)(6)(ii) | 12.10.1, 12.10.5 |
| R9 | Incident response testing | IR-3 | 5.24 (partial) | CC7.4 (partial) | n/a | 12.10.2 |
| R10 | Lessons learned | IR-4 | 5.27 | CC7.5 | 164.308(a)(6)(ii) (partial) | 12.10.6 |
| R11 | Evidence collection | IR-4, AU-9 (partial) | 5.28 | CC7.4 (partial) | n/a | n/a |
| R12 | Event reporting by staff | IR-6 | 6.8 | CC2.2 (partial) | 164.308(a)(6)(ii) | 12.10.1 (partial) |
| R13 | Business continuity and DR plan | CP-2, CP-10 | 5.29, 5.30 | A1.2, CC9.1 | 164.308(a)(7)(i), 164.308(a)(7)(ii)(B), 164.308(a)(7)(ii)(C) | 12.10.1 (partial) |
| R14 | Continuity and recovery testing | CP-4 | 5.30 | A1.3 | 164.308(a)(7)(ii)(D) | n/a |

### Delivery

| # | Control objective | NIST 800-53 r5 | ISO 27001:2022 Annex A | SOC 2 TSC | HIPAA Security Rule | PCI DSS 4.0.1 |
|---|---|---|---|---|---|---|
| L1 | Change management | CM-3, CM-4 | 8.32 | CC8.1 | n/a | 6.5.1, 6.5.2 |
| L2 | Secure development lifecycle | SA-3, SA-8, SA-15 | 8.25, 8.27 | CC8.1 | n/a | 6.2.1 |
| L3 | Security requirements for applications | SA-4 | 8.26 | CC8.1 (partial) | n/a | 6.2.1, 6.4.1 |
| L4 | Secure coding and developer training | SA-8, SA-11 | 8.28 | CC8.1 (partial) | n/a | 6.2.2, 6.2.4 |
| L5 | Code review and security testing before release | SA-11 | 8.29 | CC8.1 | n/a | 6.2.3, 6.2.3.1 |
| L6 | Separation of dev, test and prod | CM-4(1) | 8.31 | CC8.1 (partial) | n/a | 6.5.3 |
| L7 | Outsourced development controlled | SA-4, SA-11 | 8.30 | CC9.2 | n/a | n/a |
| L8 | Public-facing web applications protected | SC-7, SI-10 | 8.26 (partial) | CC6.6 | n/a | 6.4.1, 6.4.2 |
| L9 | Payment page script integrity | SI-7 | 8.9, 8.16 (partial, see note) | n/a | n/a | 6.4.3, 11.6.1 |

### Physical (supporting, usually inherited from cloud and colocation providers)

| # | Control objective | NIST 800-53 r5 | ISO 27001:2022 Annex A | SOC 2 TSC | HIPAA Security Rule | PCI DSS 4.0.1 |
|---|---|---|---|---|---|---|
| P1 | Physical access to facilities | PE-2, PE-3 | 7.1, 7.2, 7.3 | CC6.4 | 164.310(a)(1) | 9.2.1, 9.3.1 |
| P2 | Workstation use and security | PL-4, AC-11 | 7.7, 8.1 | CC6.4 (partial) | 164.310(b), 164.310(c) | n/a |

### AI Systems

| # | Control objective | NIST reference | ISO reference | SOC 2 TSC | HIPAA | PCI DSS 4.0.1 |
|---|---|---|---|---|---|---|
| A1 | AI system inventory and governance | NIST AI RMF 1.0 (Govern, Map); 800-53 CM-8, PM-5 for inventory | ISO/IEC 42001:2023 (separate standard); 27001 5.9 for inventory | CC3.2 (partial, risk identification) | n/a (covered through 164.308(a)(1)(ii)(A) if ePHI is used) | n/a (covered through 12.3.1 if CHD is in scope) |
| A2 | AI vendor and data use assessment | NIST AI 600-1 (Generative AI profile); SA-9 | 27001 5.19, 5.23 | CC9.2 | 164.308(b)(1) | 12.8.1 |

## Notes on rows marked "see note"

- G9 and G24: NIST SP 800-53 Rev. 5 has no single control for "identify legal obligations" or "retain documentation". Each family's -1 control requires documented policy and procedures, and PL-2 requires the system security plan to give an overview of the system's security and privacy requirements, which is where legal obligations and documentation rules are normally recorded. That is why PL-2 is cited as a partial match.
- D9 and L9: ISO/IEC 27001:2022 Annex A has no single integrity-monitoring control. Organisations usually cite 8.9 (configuration management) and 8.16 (monitoring). Decide once, record the choice in a [decision record](../../../shared/decision-record.md), and apply it consistently.

## Worked example

> Fictional. Example Payments Ltd is SOC 2 Type II, ISO 27001 certified, PCI DSS service provider Level 2, and a HIPAA business associate for one health-insurer customer.

Internal control **IAM-06 Quarterly access review** attaches to row I6. Mapped requirements and their strictest parameters:

| Framework | ID | Parameter that drives the design |
|---|---|---|
| NIST 800-53 | AC-2 | Organisation-defined review frequency (set to quarterly in system security plan) |
| ISO 27001 | 5.18 | Review at planned intervals |
| SOC 2 | CC6.2, CC6.3 | Periodic review; auditor samples 2 of 4 quarters |
| HIPAA | 164.308(a)(4)(ii)(C) | Review access establishment and modification per policy |
| PCI DSS | 7.2.4 | All user accounts and privileges reviewed at least once every six months |
| PCI DSS | 7.2.5.1 | Application and system account access reviewed periodically per targeted risk analysis |

**Design decision:** quarterly review for all in-scope systems satisfies every row (PCI's six-month minimum is met with margin). Service accounts are included in the same review to cover 7.2.5.1, with the frequency justified in the targeted risk analysis (12.3.1).

**Evidence once, used five times:** the Q3 review ticket (export, reviewer decisions, removal tickets, completion timestamps) is tagged `IAM-06 | AC-2 | 5.18 | CC6.2 | CC6.3 | 164.308(a)(4)(ii)(C) | 7.2.4 | 7.2.5.1` in the evidence library. Run via [../runbooks/quarterly-access-review.md](../runbooks/quarterly-access-review.md).

## Done when

- [ ] Every internal control maps to at least one row, and every in-scope framework ID maps to at least one internal control (no orphans either way).
- [ ] Partial mappings are marked and have a note on what is missing.
- [ ] Strictest parameter per row is recorded and used in the test procedure.
- [ ] Each framework version is stated in the front-matter and checked against the official source this year.
- [ ] HIPAA rows re-checked against the current status of the Security Rule rulemaking.
- [ ] Auditor for each framework has seen and accepted the mapping for in-scope rows.
