# Mappings

Mappings live in separate files from the catalogue on purpose. When the CEN/CENELEC JTC 13
harmonised standards stabilise, mappings will need rewriting — and that must be possible
without touching a single requirement record.

## `cwe.yaml`

28 mappings across 13 Annex I requirements, plus 10 requirements explicitly recorded as
unmapped. `cra-controls mappings` prints them and runs the two gates below; it is also the CI
check.

**Scope is Annex I only.** CWE classifies product weaknesses, so it applies to product
properties (Part I) and, thinly, to vulnerability handling (Part II). Annex II is user
information and is excluded as a class, stated openly in the file's `scope` block rather than
listed requirement by requirement.

**Part II is almost entirely unmapped, and that is the honest finding.** Seven of its eight
points are process obligations — remediate without delay, test regularly, run a disclosure
policy — and CWE does not classify processes. Only the SBOM point (`CRA-A1-P2-01`) maps, and
only at `low` confidence, because the mapping is to the weaknesses an SBOM helps *detect*
(unmaintained and vulnerable dependencies), not to a weakness in the requirement itself.

### Two gates, enforced in CI

1. **Every CWE name matches the pinned MITRE reference.** `cwe-reference.json` holds the
   official names for exactly the CWEs used, taken from the MITRE CWE List (view 1000) with the
   version and retrieval date recorded. A `cwe_name` that disagrees with its number fails the
   check — the mapping equivalent of an uncited quotation. `cwe.yaml` and the reference are both
   generated from authoritative data, so a name cannot be wrong by construction, and the gate
   catches later drift.
2. **Coverage is exhaustive within scope.** Every in-scope requirement is either mapped or
   listed under `unmapped` with a one-line reason. No silent gaps.

## Normalisations applied to identifiers

The Act does not print its labels consistently. Confirmed against the Official Journal:

| | Points | Sub-points |
|---|--------|------------|
| Annex I, EN | `(1)` `(2)` | `(a)` `(b)` |
| Annex I, PL | `1)` `2)` | `a)` `b)` |
| Annex II, EN | `1.` `2.` | `(a)` `(b)` |

Three conventions inside one act, and two of them inside one annex depending on which language
version you read. An identifier that quoted the printed label would therefore be
language-dependent, which defeats the purpose. So the identifier normalises:

| Source label | In the record | In the identifier |
|--------------|---------------|-------------------|
| `(1)` / `1)` / `1.` | `point: "1"` | `01` |
| `(2)(b)` / `2) b)` | `point: "2"`, `subpoint: "b"` | `02b` |

Zero padding exists so identifiers sort lexicographically in the same order they appear in
the Act. It is a **deliberate transformation, not a quotation** — do not "correct" the
catalogue to match any one printed label.

The `point` field always holds the label as printed, without parentheses. If you need to
render a citation the way the Official Journal prints it, use `point`/`subpoint`, never the
identifier.

### Entry shape

Every mapping entry carries:

- `requirement_id` — must resolve against the catalogue
- `cwe` — the CWE identifier, e.g. `CWE-311`
- `cwe_name` — the official MITRE name, checked against `cwe-reference.json`
- `rationale` — one sentence saying why this CWE is implicated
- `confidence` — `high` | `medium` | `low`

`low` confidence entries are kept, not deleted. A weak mapping that is labelled weak is more
useful than a silent gap, because it tells the next reader that somebody already looked.

A mapping is an interpretation of an interpretation: the requirement record is already an
authorial split of the legal text, and the CWE link is a second judgement on top of it. So
`confidence: high` is the minority — currently 7 of 28, all on direct negations like "missing
encryption" for the confidentiality requirement.

When the CEN/CENELEC JTC 13 harmonised standards stabilise, these mappings will need revisiting.
Keeping them in their own files, separate from the requirement records, is what makes that
possible without touching the catalogue.
