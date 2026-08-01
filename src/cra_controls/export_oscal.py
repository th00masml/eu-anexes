"""Export the catalogue as an OSCAL catalog.

OSCAL (NIST) supplies the *format*. It contains none of the CRA's content, so this is an
export target rather than a competitor.

Determinism
-----------
OSCAL requires a catalog `uuid` and a `last-modified` timestamp, and both are non-deterministic
if generated the obvious way. A catalogue that produces a different file on every run cannot be
diffed, cached, or checked in CI, so both are derived from the data instead:

* `uuid` is a UUIDv5 over a canonical serialisation of the records. Same records, same UUID;
  change any citation and it changes.
* `last-modified` is the latest `citation.retrieved` date in the catalogue, at midnight UTC.
  It answers "when was this content last taken from the source", which is the question a
  consumer actually has, and it does not consult the clock.

Editorial content is fenced off
-------------------------------
Quoted text goes in `statement` parts. Our own commentary -- the splitting rationale and open
questions -- goes in a `guidance` part that says in its own prose that it is editorial. A
consumer must never be able to mistake our reading of the Act for the Act.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from pathlib import Path
from typing import Any

from cra_controls import __version__
from cra_controls.data import load_all
from cra_controls.mappings import load_mappings
from cra_controls.models import Catalogue, Requirement

OSCAL_VERSION = "1.1.2"

#: Committed build artefact. CI asserts it is current, exactly as it does for the JSON Schema.
DIST_PATH = Path(__file__).resolve().parents[2] / "dist" / "oscal-catalog.json"

#: Namespace for our own props, so they cannot collide with OSCAL-defined names.
NS = "https://github.com/th00masml/eu-anexes/ns/oscal"

#: Fixed namespace for deterministic UUID derivation.
_UUID_NS = uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/th00masml/eu-anexes")

TITLE = "Regulation (EU) 2024/2847 (Cyber Resilience Act) — essential requirements"

_GROUPS: list[tuple[str, str, str, str | None]] = [
    ("cra-a1-p1", "Annex I Part I — Cybersecurity requirements relating to the properties of "
                  "products with digital elements", "I", "I"),
    ("cra-a1-p2", "Annex I Part II — Vulnerability handling requirements", "I", "II"),
    ("cra-a2", "Annex II — Information and instructions to the user", "II", None),
]

_EDITORIAL_PREFACE = (
    "Editorial note, not part of the Regulation. The following records how this requirement "
    "was split out of the source text and which terms the Act leaves undefined."
)


def _title(citation: str, limit: int = 100) -> str:
    """A readable title, derived from the citation by truncation at a word boundary.

    OSCAL requires a control title and the Act supplies none, so this is derived rather than
    quoted. The authoritative text is always the `statement` part; a prop on every control says
    so, so the derivation cannot be mistaken for source text.
    """
    text = citation.strip()
    if len(text) <= limit:
        return text.rstrip(";.")
    cut = text[:limit].rsplit(" ", 1)[0]
    return cut.rstrip(",;:") + "..."


def _props(record: Requirement) -> list[dict[str, str]]:
    props = [
        {"name": "label", "value": record.id},
        {"name": "annex", "ns": NS, "value": record.annex.value},
        {"name": "point", "ns": NS, "value": record.point},
        {"name": "verifiability", "ns": NS, "value": record.verifiability.value},
        {"name": "status", "ns": NS, "value": record.status.value},
        {"name": "source-url", "ns": NS, "value": str(record.citation.source_url)},
        {"name": "retrieved", "ns": NS, "value": record.citation.retrieved.isoformat()},
        {"name": "title-derivation", "ns": NS, "value": "truncated-from-statement"},
    ]
    if record.part is not None:
        props.insert(2, {"name": "part", "ns": NS, "value": record.part.value})
    if record.subpoint:
        props.append({"name": "subpoint", "ns": NS, "value": record.subpoint})
    if record.superseded_by:
        props.append({"name": "superseded-by", "ns": NS, "value": record.superseded_by})
    return props


def _parts(record: Requirement) -> list[dict[str, Any]]:
    parts: list[dict[str, Any]] = [
        {
            "id": f"{record.id}_smt",
            "name": "statement",
            "prose": record.citation.en,
            "props": [{"name": "language", "ns": NS, "value": "en"}],
        }
    ]
    if record.translation.pl:
        parts.append(
            {
                "id": f"{record.id}_smt.pl",
                "name": "statement",
                "prose": record.translation.pl,
                "props": [{"name": "language", "ns": NS, "value": "pl"}],
            }
        )

    guidance = [_EDITORIAL_PREFACE, record.interpretation.split_rationale]
    guidance.extend(record.interpretation.open_questions)
    parts.append(
        {
            "id": f"{record.id}_gdn",
            "name": "guidance",
            "prose": "\n\n".join(guidance),
            "props": [{"name": "editorial", "ns": NS, "value": "true"}],
        }
    )
    return parts


CweMap = dict[str, list[dict[str, str]]]


def _links(record: Requirement, cwe_by_requirement: CweMap) -> list[dict[str, str]]:
    """CWE links for a control, as OSCAL `links` with rel="related".

    These are our editorial mapping, not part of the Act, so every link says so in its text and
    the control's guidance part already announces that our commentary is editorial. Links are
    sorted for determinism.
    """
    out = []
    for m in sorted(cwe_by_requirement.get(record.id, []), key=lambda m: m["cwe"]):
        number = m["cwe"].removeprefix("CWE-")
        text = (
            f"{m['cwe']} {m['cwe_name']} "
            f"(editorial mapping, confidence: {m['confidence']})"
        )
        out.append(
            {
                "href": f"https://cwe.mitre.org/data/definitions/{number}.html",
                "rel": "related",
                "text": text,
            }
        )
    return out


def _control(record: Requirement, cwe_by_requirement: CweMap) -> dict[str, Any]:
    control: dict[str, Any] = {
        "id": record.id,
        "title": _title(record.citation.en),
        "props": _props(record),
        "parts": _parts(record),
    }
    links = _links(record, cwe_by_requirement)
    if links:
        control["links"] = links
    return control


def _canonical(records: list[Requirement]) -> str:
    """Content fingerprint input. Only the fields a consumer would call a change."""
    return json.dumps(
        [
            {
                "id": r.id,
                "en": r.citation.en,
                "pl": r.translation.pl,
                "verifiability": r.verifiability.value,
                "status": r.status.value,
            }
            for r in sorted(records, key=lambda r: r.id)
        ],
        sort_keys=True,
        ensure_ascii=False,
    )


def build(catalogues: list[Catalogue] | None = None) -> dict[str, Any]:
    catalogues = catalogues if catalogues is not None else load_all()
    records = [r for c in catalogues for r in c.requirements]
    if not records:
        raise ValueError("refusing to export an empty catalogue")

    cwe_by_requirement: CweMap = {}
    for m in load_mappings().mappings:
        cwe_by_requirement.setdefault(m.requirement_id, []).append(
            {"cwe": m.cwe, "cwe_name": m.cwe_name, "confidence": m.confidence}
        )

    groups = []
    for group_id, title, annex, part in _GROUPS:
        def in_group(r: Requirement, annex: str = annex, part: str | None = part) -> bool:
            if r.annex.value != annex:
                return False
            if part is None:
                return r.part is None
            return r.part is not None and r.part.value == part

        members = sorted((r for r in records if in_group(r)), key=lambda r: r.id)
        if members:
            groups.append(
                {
                    "id": group_id,
                    "title": title,
                    "controls": [_control(r, cwe_by_requirement) for r in members],
                }
            )

    digest = hashlib.sha256(_canonical(records).encode("utf-8")).hexdigest()
    last_modified = max(r.citation.retrieved for r in records)

    return {
        "catalog": {
            "uuid": str(uuid.uuid5(_UUID_NS, digest)),
            "metadata": {
                "title": TITLE,
                "last-modified": f"{last_modified.isoformat()}T00:00:00+00:00",
                "version": __version__,
                "oscal-version": OSCAL_VERSION,
                "props": [
                    {"name": "content-digest", "ns": NS, "value": f"sha256:{digest}"},
                    {
                        "name": "disclaimer",
                        "ns": NS,
                        "value": "Not legal advice and not a conformity assessment. "
                        "Quoted text is reproduced from EUR-Lex; see DISCLAIMER.md.",
                    },
                ],
            },
            "groups": groups,
        }
    }


def render(catalogues: list[Catalogue] | None = None) -> str:
    """Serialise deterministically: sorted keys, fixed indent, trailing newline."""
    return (
        json.dumps(build(catalogues), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    )
