# SOURCES

What in this catalogue has been checked, against what, and how far that check goes.

Last pass: **2026-07-24.**

---

## 1. Primary source

Regulation (EU) 2024/2847, Official Journal of the European Union, OJ L of 20 November 2024,
81 pages, ELI `http://data.europa.eu/eli/reg/2024/2847/oj`.

Two renderings of the same act were used, in different roles:

| Rendering | Role | URL |
|-----------|------|-----|
| OJ PDF, EN and PL | **the authority** — every citation is verified against it | `.../TXT/PDF/?uri=OJ:L_202402847` |
| EUR-Lex HTML, EN and PL | **the reading source** — structure is explicit in the markup | `.../TXT/HTML/?uri=OJ:L_202402847` |

Annex I occupies pages 68–69 of 81 in the PDF; Annex II begins on page 70.

**This is the Official Journal text, not a secondary source.** Records drawn from it are
eligible for `status: verified`.

## 2. Why the HTML is read and the PDF is the authority

The first attempt read the PDF directly. That works for Annex I Part II and fails elsewhere,
in two ways that are worth recording because anyone re-ingesting this will hit them:

- **`pdfminer.six` detaches the marker column.** On the Polish Annex I it emits `j) k) l)`
  together as one text box, separated from the bodies they label. `LAParams(boxes_flow=None)`
  fixes that particular case but not the next one.
- **`pdfminer.six` misplaces a word.** In Polish Part I point (2)(l) it renders
  *"…dzięki rejestrowaniu **dostarczają** i monitorowaniu…"* — the verb lands mid-sentence.
- **`pypdf` preserves reading order but sprays spaces inside words** (`cybersecur ity`,
  `Par t II`), a faithful rendering of the OJ's justified kerning. Its text is fine for
  comparison after whitespace is stripped, but unusable as citation text.

Neither extractor is usable alone. The HTML has no such problem: each point label sits in its
own table cell, so the structure is explicit and there is no reading order to reconstruct and
no marker heuristics involved.

## 3. Verification method

Every citation, in both languages, is checked by **containment**: the quoted text must occur
verbatim in the PDF text of the annex pages once whitespace is removed from both sides. The
build refuses to write the catalogue otherwise.

Containment rather than slicing, deliberately — it asks the question that actually matters
("does this exact sentence occur in the authentic act?") and needs no marker heuristics, which
is precisely what made the earlier PDF-slicing attempts fragile.

For Annex I Part II there is an additional, stronger result: **three independent readings —
`pdfminer.six`, `pypdf`, and the HTML — agree on all eight points in both languages.**

Normalisation applied to quoted text:

- NBSP (U+00A0), used throughout the OJ HTML, folded to a normal space;
- runs of whitespace collapsed to a single space;
- page furniture (running headers, ELI footers, page numbers) excluded.

No other character was substituted, added or deleted.

### Residual risk

Containment proves the sentence exists in the PDF. It does not prove that the **boundaries**
between points are right — a mis-split would still produce two substrings that each occur in
the source. The structural HTML parse is what guards the boundaries, and it is a single source
for that particular property. A human read-through against the PDF is still worth doing before
first public release, and is the one check not yet performed.

## 4. Confirmed structure

### Annex I — ESSENTIAL CYBERSECURITY REQUIREMENTS

| | |
|---|---|
| Subdivision | **Part I** and **Part II** (not "Section 1/2") |
| Part I | Two points: `(1)`, and `(2)` carrying sub-points `(a)`–`(m)`, **13** of them |
| Part II | Eight points `(1)`–`(8)`, **no** sub-points |

Part I point (2) is a **chapeau**: "On the basis of the cybersecurity risk assessment referred
to in Article 13(2) and where applicable, products with digital elements shall:". It is kept as
its own record, `CRA-A1-P1-02`, because it conditions all thirteen sub-points. Folding it into
each sub-point would make those citations non-verbatim; dropping it would lose a material
qualifier.

### Annex II — INFORMATION AND INSTRUCTIONS TO THE USER

Nine numbered points. Point 8 is a chapeau governing sub-points `(a)`–`(f)`. Annex II is not
divided into parts, so its identifiers omit the `-P` segment.

The Act cites its own structure as, for example, "Part I, point (2)(c), of Annex I"
(Annex II, point 8(e)) — which is the hierarchy the identifier grammar encodes.

## 5. Confirmed — label formatting differs by language version

The reason identifiers normalise rather than quote:

| | Points | Sub-points |
|---|--------|------------|
| Annex I, EN | `(1)` `(2)` | `(a)` `(b)` |
| Annex I, PL | `1)` `2)` | `a)` `b)` |
| Annex II, EN | `1.` `2.` | `(a)` `(b)` |

An identifier that quoted the printed label would be language-dependent, which defeats its
purpose.

## 6. Confirmed — Article 71, verbatim

> **Article 71 — Entry into force and application**
>
> 1. This Regulation shall enter into force on the twentieth day following that of its
>    publication in the Official Journal of the European Union.
>
> 2. This Regulation shall apply from 11 December 2027. However, Article 14 shall apply from
>    11 September 2026 and Chapter IV (Articles 35 to 51) shall apply from 11 June 2026.

| Date | Meaning | Status |
|------|---------|--------|
| 10 Dec 2024 | Entry into force (20th day after publication on 20 Nov 2024) | derived by arithmetic |
| **11 Jun 2026** | **Chapter IV, Articles 35 to 51** | confirmed verbatim |
| 11 Sep 2026 | Article 14 — reporting obligations | confirmed verbatim |
| 11 Dec 2027 | General application | confirmed verbatim |

The 11 June 2026 date was **not** in the portfolio plan and is the earliest of the three.
Chapter IV concerns notification of conformity assessment bodies; nothing in the portfolio
depends on it today, so it is recorded rather than acted on.

## 7. Still unverified

| Item | Status |
|------|--------|
| EUR-Lex reuse terms for quoted text | **not checked** — blocks public release |
| Human read-through of the 38 citations | not done — see §3 |
| Point boundaries independently of the HTML parse | single-source — see §3 |
| Annexes III–VIII | not examined |
| Article 13 paragraph numbering (support period) | `[VERIFY]`, referenced by `CRA-A2-07` |
| Mapping to harmonised standards | CEN/CENELEC JTC 13 work in progress; nothing stable to map to |

## 8. Reproducing this

The ingest scripts are not part of the repository — they were one-off tools. To redo the
extraction after an amending act:

1. Download the OJ PDFs **and** the EUR-Lex HTML, both languages, from the URLs in §1.
2. Parse the HTML structurally: `div#anx_I` / `div#anx_II`, then walk the tables. The point
   label is in its own `<td>`; nested tables are sub-points under a chapeau.
3. Fold NBSP to a space and collapse whitespace.
4. Extract the annex pages of both PDFs with `pypdf` and squash all whitespace.
5. Assert every citation occurs in the corresponding squashed PDF corpus. Abort on any miss.
6. Emit records with `status: verified` only where both language versions are present.

Do **not** slice the PDF text by searching for `(1)`, `(2)`, … — the annex pages carry the tail
of the preceding part, and `Article 13(2)` inside the Part I chapeau is not a marker. Both
mistakes were made and caught here.

Promoting these scripts into `tools/` is a reasonable future change; they were kept out of
v0.1 to hold scope.
