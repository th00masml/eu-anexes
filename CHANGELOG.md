# Changelog

## Versioning rule

This repository publishes data that other repositories depend on by identifier. The version
number describes what changed for a consumer:

| Change | Bump |
|--------|------|
| **The text of any `citation` changes** | **MAJOR** |
| An identifier is withdrawn, superseded, or its meaning changes | MAJOR |
| The record schema gains a required field, or the ID grammar narrows | MAJOR |
| A new requirement record is added | minor |
| A new optional field, a new export format, a new mapping file | minor |
| A rationale, translation, or comment is corrected without changing a citation | patch |

The first rule is the one that matters. Consumers quote our citations in their own output;
if a citation changes underneath them, their documentation silently becomes wrong. That is a
breaking change even though no code moved.

Identifiers are **never reused and never renumbered.** A withdrawn requirement stays in the
catalogue with `status: withdrawn`.

## Unreleased

### Added

- Requirement record model, with the identifier grammar frozen before any content was entered:
  `CRA-A{annex}-P{part}-{point}{subpoint}`.
- JSON Schema generated from the models, with a CI check that fails on a stale or hand-edited
  file.
- Citation gate: a record without `citation.en`, `citation.source_url` or `citation.retrieved`
  fails the build.
- Cross-field validation: the identifier must agree with `annex`/`part`/`point`/`subpoint`.
- Promotion gate: `status: verified` requires Polish text and a citation free of `[VERIFY]`
  markers.
- Empty catalogue files for Annex I and Annex II.
- `catalogue/SOURCES.md` recording a provisional structural verification pass.

- **Annexes I and II complete: 38 records, all `status: verified`.** Annex I Part I (15),
  Annex I Part II (8), Annex II (15). English and official Polish text throughout.
- Chapeaux kept as their own records — `CRA-A1-P1-02` and `CRA-A2-08` — because each conditions
  the sub-points beneath it and dropping either would lose a material qualifier.
- Completeness contract: expected identifiers written out in full, chapeau/sub-point
  relationships asserted, and the anchors other repositories depend on pinned —
  `CRA-A1-P2-01` for `cra-sbom-gate`, and `-02b/-02c/-02e/-02l` for `cra-reference-device`.
- `cra-controls list` with composable filters and `table` / `ids` / `json` output. The
  catalogue ships inside the wheel, so it works without a checkout.
- Output is forced to UTF-8: on a Windows console the Polish citations would otherwise be
  silently corrupted when redirected to a file.

- **OSCAL catalog export**, committed as `dist/oscal-catalog.json` and gated in CI. Byte
  reproducible: the catalog `uuid` is a UUIDv5 over a fingerprint of the records and
  `last-modified` is the latest `citation.retrieved` date, so neither consults the clock.
- The export fences editorial content off from quoted text: statements carry the Act, a
  `guidance` part carries our commentary and says so, derived control titles are flagged with a
  `title-derivation` prop, and CWE links are labelled editorial in their text.
- **CWE mappings** (`mappings/cwe.yaml`): 28 mappings across 13 Annex I requirements, 10
  requirements explicitly marked unmapped. Names are checked against a pinned MITRE reference
  (`cwe-reference.json`, view 1000, version recorded); coverage is exhaustive within scope.
  Annex II is excluded as a class. Part II is almost entirely unmapped — process obligations,
  which CWE does not classify — and only the SBOM point maps, at low confidence.
- `cra-controls mappings` shows and checks the mappings; it is the CI gate.
- CWE links added to the OSCAL export, sorted for determinism and labelled editorial.
- **`dist/catalogue.json`**: the whole catalogue plus the CWE mappings in one JSON bundle, with
  a content digest and the disclaimer inside it. Committed and gated like the OSCAL export;
  `export --format=all` handles both.
- **Packaging.** PyPI metadata completed (SPDX `Apache-2.0 AND CC-BY-4.0`, URLs, classifiers);
  the wheel and sdist carry the catalogue and mappings, so a clean `pip install` runs the CLI
  with no checkout. An **`@cra/controls` npm package** ships `catalogue.json` and
  `oscal-catalog.json` with typed helpers (`byId`, `select`) and the disclaimer. A tag-driven
  `release` workflow stamps the version, runs the gate, and publishes to PyPI (trusted
  publishing), npm, and a GitHub release. See `RELEASING.md`.
- Windows stdout is forced to UTF-8 with newline translation disabled, so a redirected
  `export > file` reproduces the committed bytes exactly.

### Verified locally

141 tests pass, `ruff check` clean, `schema_gen --check` and `export --format=all --check`
current, the mappings pass both gates, both the wheel and sdist build and a clean install runs
the CLI without a checkout, and the npm package packs to the six expected files. Both exports
are byte-identical across processes with differing `PYTHONHASHSEED`, and a redirected export
matches the committed file byte-for-byte.

### Not yet done before a public release (human sign-off, not code)

- EUR-Lex reuse terms for the quoted text.
- A human read-through of the 38 citations against the Official Journal PDF.
- Replace the `OWNER` placeholder in URLs with the real repository owner.
- Annexes III–VIII are not examined.
- Full licence texts are linked rather than shipped; see `LICENSE`.
- **EUR-Lex reuse terms for the quoted text are unverified.** This blocks public release.
- The 38 citations have not been read against the PDF by a human. Each is proven to occur
  verbatim in the authentic PDF, but the *boundaries* between points rest on a single
  structural parse of the HTML.
