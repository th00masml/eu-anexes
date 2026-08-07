# Assessment of the `cra-controls` repository — scientific and commercial dimensions

> This document assesses the repository for scientific usefulness and commercial
> potential. It is not a compliance assessment and does not replace legal advice.

---

## 1. Repository overview

`cra-controls` is a machine-readable catalogue of Annexes I and II of Regulation
(EU) 2024/2847 (Cyber Resilience Act) with stable, citable identifiers. Each of
the 38 records contains:

- a unique identifier (e.g. `CRA-A1-P1-02e`),
- a quotation from the Official Journal in English and Polish,
- metadata: requirement type, verifiability, status, source.

The code is written in Python; the data catalogue is published simultaneously as
a PyPI package (`cra-controls`) and an npm package (`@cra/controls`). Export to
the OSCAL format (NIST) enables integration with GRC tooling.

---

## 2. Scientific assessment

### 2.1 Research value

| Criterion | Rating | Rationale |
|-----------|--------|-----------|
| Citation traceability | ✅ high | Every record has an immutable identifier and a quotation verified against the Official Journal PDF. This enables precise referencing in academic publications. |
| Reproducibility | ✅ high | Exports are deterministic (UUIDv5 instead of random, timestamps from data rather than the system clock). Tests enforce byte-level consistency. |
| Methodological transparency | ✅ high | `catalogue/SOURCES.md` documents the extraction method, residual risks, and what remains unverified. |
| Scope | ⚠️ limited | Covers only Annexes I and II. Annexes III–VIII are not included. |
| CWE mappings | ✅ valuable | 28 mappings for 13 requirements, with justification for the absence of mappings for process requirements. Pinning MITRE references ensures name consistency. |
| Data openness | ✅ CC-BY-4.0 | Catalogue data is licensed to allow citation and redistribution. |

### 2.2 Research applicability

The repository is useful for research in the following areas:

- **Regulatory cybersecurity** — enables systematic reference to specific provisions
  of the Act and their comparison with other frameworks (ISO 27001, NIST CSF,
  CIS Controls).
- **Requirements engineering** — a catalogue with stable IDs can serve as input
  for requirements traceability analyses, literature reviews, and systematic maps.
- **Legal informatics** — the identifier structure and OSCAL export are an example
  of formal representation of normative text, useful as a case study.
- **Compliance analysis** — the `verifiability` field (automatable / manual /
  documentary) is a preliminary classification of machine verifiability that can
  be developed and tested empirically.

### 2.3 Scientific limitations

- The CWE mapping was produced by a single author and has not undergone independent
  peer review.
- The `verifiability` classification is an interpretation, not an established legal
  fact.
- Annexes III–VIII are not covered; these include requirements for high-risk products
  (Annex III) and conformity assessment requirements (Annexes IV–VIII).
- Ingest scripts (extraction scripts from HTML/PDF) are not available in the
  repository, which limits full reproducibility of the catalogue creation process.

---

## 3. Commercial assessment

### 3.1 Market value

| Criterion | Rating | Rationale |
|-----------|--------|-----------|
| Time to market | ✅ optimal | The CRA has been in force since 10 December 2024; general application from 11 December 2027. The 3-year window is the period of mass compliance tooling deployment. |
| Ecosystem integration | ✅ good | Python (PyPI) and npm packages, OSCAL export — low integration barrier for GRC tool vendors, IDEs, SBOM tools, and scanners. |
| Identifier stability | ✅ key advantage | Identifiers are never changed or reassigned. Client products can embed them without risk of regression. |
| Code licence | ✅ Apache-2.0 | Includes a patent clause — a requirement for corporate adoption. |
| Data licence | ⚠️ CC-BY-4.0 (EUR-Lex terms unconfirmed) | The attribution requirement is fulfillable; however, the terms of reuse for text from EUR-Lex have not yet been verified — this is the only blocker before the first public release. |
| Product completeness | ✅ high | CLI, exports, JSON schema, tests, CI, release pipeline — production-ready. |

### 3.2 Possible commercial models

1. **Open-source component in GRC/compliance tools** — platform vendors such as
   ServiceNow, Archer, Drata, and Vanta can embed the catalogue as a reference
   data layer without building their own extraction from the Official Journal.

2. **Integration with SBOM/SCA tools** — identifiers such as `CRA-A1-P1-02a`
   (encryption) or `CRA-A1-P1-02e` (data in transit protection) with CWE mappings
   can be consumed directly by security scanners (Grype, Trivy, OWASP
   Dependency-Check) to explain why a given vulnerability is relevant to compliance.

3. **Policy-as-code layer** — the OSCAL export enables use in policy evaluation
   tools (e.g. OpenSCAP, Compliance Operator in Kubernetes).

4. **Advisory and training services** — citable IDs make it possible to create
   coverage matrices and gap audits that can be sold as professional services.

### 3.3 Commercial risks

| Risk | Level | Note |
|------|-------|-------|
| EUR-Lex terms for quoted text | 🔴 blocking | Must be clarified before public release. |
| Coverage limited to Annexes I–II | 🟡 moderate | Customers may need Annexes III–VIII; vendors will need to extend the catalogue themselves or wait. |
| No manual verification of the 38 quotations | 🟡 moderate | SOURCES.md documents this as an open item. Failing to address it before release risks reputational damage. |
| Competition from standardisation bodies | 🟢 low | CEN/CENELEC JTC 13 is working on harmonised standards; mappings to those standards will only be possible after they stabilise. The repository is ahead of that wave. |
| Obsolescence after legislative amendment | 🟢 low | The identifier protocol (no reuse, `superseded_by`) handles amendments. |

---

## 4. Summary

### Scientific

The repository stands out for its **high methodological rigour**: byte-level
verification of quotations against the Official Journal PDF, deterministic exports,
and honest documentation of what has not yet been verified. For a researcher, this
is a rare quality in projects of this kind. The main limitation is the incomplete
scope (Annexes III–VIII) and the absence of ingest scripts in the repository.

**Scientific rating: good, with potential for extension.**

### Commercial

The repository is technically ready for integration: it has a stable API, two
package formats, an OSCAL export, and rigorous CI. The only legal blocker remains
the EUR-Lex terms — once clarified, the project can be released and serve as the
foundation for CRA compliance tooling across the broader ecosystem.

**Commercial rating: high technical readiness; one legal blocker to resolve.**
