# cra-controls

Annexes I and II of Regulation (EU) 2024/2847 (the Cyber Resilience Act) as a versioned,
machine-readable control catalogue with stable, citable identifiers.

> **[Read DISCLAIMER.md](DISCLAIMER.md) first.** This is not legal advice and not a conformity
> assessment. It is a structured reading aid for a legal text.

## What this is not

- It does not tell you whether you comply with anything.
- It does not score, rate, or measure coverage.
- It is not a substitute for reading the Regulation on EUR-Lex.

## Why it exists

Everyone starting CRA work today retypes Annex I into their own spreadsheet, because there is
no canonical identifier for a single requirement. Two teams both saying "we meet the update
requirement" mean different sentences of the Act, and no tool can reference those sentences
programmatically.

This repository mints those identifiers and keeps each one attached to a quotation somebody
can check.

## Status

**Annexes I and II are complete and verified against the Official Journal** — 38 records, each
carrying the English text and the official Polish text.

| Block | Records | Identifiers |
|-------|---------|-------------|
| Annex I Part I | 15 | `CRA-A1-P1-01`, `CRA-A1-P1-02`, `CRA-A1-P1-02a` … `-02m` |
| Annex I Part II | 8 | `CRA-A1-P2-01` … `CRA-A1-P2-08` |
| Annex II | 15 | `CRA-A2-01` … `CRA-A2-09`, `CRA-A2-08a` … `-08f` |

Citations are read from the EUR-Lex HTML, where point labels sit in their own table cells, and
every one is then verified to occur verbatim in the Official Journal PDF. See
[catalogue/SOURCES.md](catalogue/SOURCES.md) for the method, the residual risk, and what
remains unverified.

## Try it

```console
$ cra-controls list --part=II --automatable
CRA-A1-P2-01  automatable  identify and document vulnerabilities and components contained...
CRA-A1-P2-07  automatable  provide for mechanisms to securely distribute updates for prod...

2 requirement(s)
This catalogue is a structured reading aid for Regulation (EU) 2024/2847. It is not legal
advice and not a conformity assessment. See DISCLAIMER.md.
```

Filters compose: `--annex`, `--part`, `--type`, `--verifiability` (or the `--automatable`
shorthand), `--status`. Output as `--format=table|ids|json`, and `--full` to stop truncating
citations. The catalogue ships inside the wheel, so this works without a checkout.

`verifiability` is our reading of whether conformance can be shown by a machine, by a person,
or only by producing evidence. It is not a statement of law — Annex I comes out 10 automatable,
8 manual, 5 documentary; all 15 of Annex II are documentary.

```console
$ cra-controls export --format=oscal > catalog.json
```

## CWE mappings

[`mappings/cwe.yaml`](mappings/cwe.yaml) links Annex I requirements to CWE weakness types —
28 mappings across 13 requirements, plus 10 requirements explicitly marked unmapped.

```console
$ cra-controls mappings --requirement=CRA-A1-P1-02e
CRA-A1-P1-02e  CWE-311   high   Missing Encryption of Sensitive Data
CRA-A1-P1-02e  CWE-319   medium Cleartext Transmission of Sensitive Information
CRA-A1-P1-02e  CWE-312   medium Cleartext Storage of Sensitive Information

$ cra-controls mappings --requirement=CRA-A1-P2-05
CRA-A1-P2-05: no CWE mapping — A coordinated vulnerability disclosure policy is a process
obligation, not a weakness.
```

Two things are deliberate and enforced in CI. **CWE names are checked against a pinned MITRE
reference**, so a name cannot silently disagree with its number. And **Part II comes out almost
entirely unmapped** — seven of its eight points are process obligations, and CWE classifies
weaknesses, not processes. Recording that honestly, rather than forcing weak links, is the
point. See [mappings/README.md](mappings/README.md).

## Exports

Two committed, CI-gated exports are generated from the catalogue:

- [`dist/catalogue.json`](dist/catalogue.json) — the whole catalogue plus the CWE mappings in
  one JSON document, with a content digest and the disclaimer inside it. This is what the npm
  package ships.
- [`dist/oscal-catalog.json`](dist/oscal-catalog.json) — an OSCAL catalog (see below).

Both are byte-reproducible and `cra-controls export --format=all --check` fails if either
drifts. Redirecting `export > file` reproduces the committed bytes exactly, on Windows too.

## Installing

```console
$ pipx install cra-controls          # or: pip install cra-controls
$ npm install @cra/controls          # data + typed helpers for JS/TS
```

```js
import { byId, select, meta } from "@cra/controls";
byId("CRA-A1-P2-01").verifiability;               // "automatable"
select({ annex: "I", verifiability: "automatable" }).length;
meta.disclaimer;                                   // travels with the data
```

Releases are tag-driven; see [RELEASING.md](RELEASING.md).

## The OSCAL export

[`dist/oscal-catalog.json`](dist/oscal-catalog.json) is generated from the catalogue and gated
in CI, exactly like the JSON Schema. OSCAL (NIST) supplies the format and none of the content,
so this is an export target, not a competing catalogue.

Two things about it are worth knowing:

**It is byte-reproducible.** OSCAL wants a catalog `uuid` and a `last-modified` timestamp, and
both are non-deterministic if generated the obvious way — which would make the artefact
undiffable and ungateable. So `uuid` is a UUIDv5 over a fingerprint of the records (change a
citation, the UUID changes), and `last-modified` is the latest `citation.retrieved` date in the
catalogue. Neither consults the clock. A test renders the export in two processes with
different `PYTHONHASHSEED` values and requires the bytes to match.

**Our commentary is fenced off from the Act.** Quoted text goes in `statement` parts, one per
language. Our splitting rationale and open questions go in a `guidance` part whose prose opens
with "Editorial note, not part of the Regulation." and which carries an `editorial` prop.
Control titles are truncated from the statement — the Act supplies no titles — and every
control carries a `title-derivation` prop saying so. A test asserts no `statement` part ever
contains editorial text.

## The identifier grammar

```
CRA-A{annex}-P{part}-{point}{subpoint}
```

| Segment | Meaning |
|---------|---------|
| `annex` | Arabic numeral of the annex, 1–8 |
| `part` | Optional; present only for annexes divided into parts |
| `point` | Two digits, zero padded, never `00` |
| `subpoint` | Optional single lowercase letter |

Examples: `CRA-A1-P1-02b`, `CRA-A1-P2-01`, `CRA-A2-07`.

Rules that hold forever:

- **Identifiers are never reused and never renumbered.** A withdrawn requirement keeps its
  identifier and gains `status: withdrawn`.
- **An identifier names a citation, not a topic.** If the quoted text changes materially, a new
  identifier is minted and the old one gains `superseded_by`.
- The grammar was frozen *before* any content was entered, and is enforced by a regex in the
  generated JSON Schema.

The source text prints labels parenthesised — `(1)`, `(a)` — so the zero padding in the
identifier is a deliberate normalisation. See [mappings/README.md](mappings/README.md).

### Structure of Annex I, confirmed against the Official Journal

- **Part I** — two points. Point (1) is a general clause; point (2) carries sub-points (a)–(m),
  thirteen of them. So nearly every Part I identifier will be `CRA-A1-P1-02a` …
  `CRA-A1-P1-02m`, and the discriminating information is the trailing letter alone.
- **Part II** — eight points, flat, no lettered sub-points: `CRA-A1-P2-01` … `CRA-A1-P2-08`.

The Act refers to its own structure the same way, for instance "Part I, point (2)(c), of
Annex I" in Annex II point 8(e).

## Repository layout

```
catalogue/annex-i.yaml      requirement records (empty by design, for now)
catalogue/annex-ii.yaml
catalogue/SOURCES.md        what has been verified, against what, with what confidence
schema/                     generated JSON Schema -- never hand-edited
mappings/                   CWE and other mappings, kept separate so they can be replaced
src/cra_controls/models.py  the source of truth for the record shape
tests/                      the contract: identifier grammar and the citation gate
```

## Development

```bash
python -m venv .venv && . .venv/bin/activate   # .venv\Scripts\activate on Windows
pip install -e ".[dev]"
pytest
ruff check .
python -m cra_controls.validate catalogue/annex-i.yaml catalogue/annex-ii.yaml
```

The JSON Schema is generated from the pydantic models and committed. After changing a model,
regenerate it with `python -m cra_controls.schema_gen --write`. CI runs `--check` and fails if
the committed file is stale or was edited by hand.

The validator's exit codes are a contract with CI: `0` valid, `1` a record failed validation,
`2` usage error or unreadable file. A parse failure must never be reported as `1` — that would
tell a user their catalogue is broken when the tool is.

## What breaks the build, on purpose

- A record with no `citation.en`, no `citation.source_url`, or no `citation.retrieved`.
- An identifier that disagrees with its own `annex`/`part`/`point`/`subpoint` fields.
- A duplicate identifier.
- A record marked `status: verified` whose citation still carries a `[VERIFY]` marker, or which
  has no Polish text.
- A stale or hand-edited JSON Schema.
- A stale OSCAL export, or one that is not byte-reproducible across processes.
- Editorial commentary leaking into a `statement` part of the OSCAL export.
- A CWE mapping whose `cwe_name` disagrees with the pinned MITRE reference.
- An in-scope requirement that is neither mapped to a CWE nor marked unmapped.

## Work order

1. ~~Freeze the record schema and the identifier grammar~~ ✅
2. ~~Citation gate, proven against deliberately broken fixtures~~ ✅
3. ~~Populate Annex I Part II — 8 records~~ ✅
4. ~~Annex I Part I and Annex II — 30 further records~~ ✅
5. ~~`list` command, with the catalogue shipped inside the wheel~~ ✅
6. ~~OSCAL exporter with a byte-identity determinism test~~ ✅
7. ~~CWE mappings, name-checked against MITRE, with exhaustive coverage~~ ✅
8. ~~Packaging: PyPI, npm (`@cra/controls`), tag-driven GitHub Release~~ ✅

The v0.1 module is feature-complete. What remains before a public release is a human sign-off,
not code — see [RELEASING.md](RELEASING.md) and [catalogue/SOURCES.md](catalogue/SOURCES.md).

Before any public release: resolve the EUR-Lex reuse terms, and read the 38 citations against
the PDF by eye. Both are open in [catalogue/SOURCES.md](catalogue/SOURCES.md).


## Licence

- **Catalogue data** (`catalogue/`, `mappings/`) — CC-BY-4.0. It is content, and attribution
  keeps the trail back to the source intact.
- **Code** (`src/`, `tests/`) — Apache-2.0. The patent grant matters for corporate adoption.

See [LICENSE](LICENSE).
