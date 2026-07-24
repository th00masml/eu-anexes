"""Export the whole catalogue as one JSON document.

This is the bundle the npm package ships, and the friendliest single artefact for any consumer
that does not speak OSCAL: all 38 requirements plus the CWE mappings in one file, with a content
digest and the disclaimer travelling inside it.

Deterministic, like the OSCAL export: sorted keys, fixed indent, trailing newline, and no field
that consults the clock.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from cra_controls import __version__
from cra_controls.data import load_all
from cra_controls.mappings import load_mappings

DIST_PATH = Path(__file__).resolve().parents[2] / "dist" / "catalogue.json"

DISCLAIMER = (
    "Not legal advice and not a conformity assessment within the meaning of Annex VIII. "
    "Quoted text is reproduced from EUR-Lex; article and annex numbers must be verified "
    "against the text on EUR-Lex. See DISCLAIMER.md."
)


def build() -> dict[str, Any]:
    records = [r for c in load_all() for r in c.requirements]
    if not records:
        raise ValueError("refusing to export an empty catalogue")
    records.sort(key=lambda r: r.id)

    requirements = [json.loads(r.model_dump_json()) for r in records]

    mapping_doc = load_mappings()
    mappings = {
        "scope": json.loads(mapping_doc.scope.model_dump_json()),
        "reference": json.loads(mapping_doc.cwe_reference.model_dump_json()),
        "entries": [json.loads(m.model_dump_json()) for m in mapping_doc.mappings],
        "unmapped": [json.loads(u.model_dump_json()) for u in mapping_doc.unmapped],
    }

    # Digest over the same content fields the OSCAL export uses, so the two artefacts move
    # together: a citation change reshapes both.
    fingerprint = json.dumps(
        [
            {
                "id": r.id,
                "en": r.citation.en,
                "pl": r.translation.pl,
                "verifiability": r.verifiability.value,
                "status": r.status.value,
            }
            for r in records
        ],
        sort_keys=True,
        ensure_ascii=False,
    )
    digest = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()

    return {
        "meta": {
            "regulation": "Regulation (EU) 2024/2847 (Cyber Resilience Act)",
            "version": __version__,
            "content_digest": f"sha256:{digest}",
            "disclaimer": DISCLAIMER,
            "annexes": ["I", "II"],
            "count": len(records),
        },
        "requirements": requirements,
        "mappings": mappings,
    }


def render() -> str:
    return json.dumps(build(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
