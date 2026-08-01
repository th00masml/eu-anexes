"""Generate ``schema/requirement.schema.json`` from the pydantic models.

The JSON Schema is a build artefact, not a hand-maintained file. Editing it by hand is a
mistake the ``--check`` mode is designed to catch.

    python -m cra_controls.schema_gen --write    # regenerate and write
    python -m cra_controls.schema_gen --check    # fail if the committed file is stale
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cra_controls.models import Requirement

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schema" / "requirement.schema.json"

_SCHEMA_ID = "https://github.com/th00masml/eu-anexes/schema/requirement.schema.json"


def generate() -> str:
    """Return the JSON Schema for a single requirement record, deterministically."""
    schema = Requirement.model_json_schema()
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["$id"] = _SCHEMA_ID
    schema["title"] = "CRA requirement record"
    # sort_keys makes the output stable across pydantic's dict ordering.
    return json.dumps(schema, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true", help="write the schema file")
    mode.add_argument("--check", action="store_true", help="fail if the file is stale")
    args = parser.parse_args(argv)

    current = generate()

    if args.write:
        SCHEMA_PATH.parent.mkdir(parents=True, exist_ok=True)
        SCHEMA_PATH.write_text(current, encoding="utf-8")
        print(f"wrote {SCHEMA_PATH}")
        return 0

    if not SCHEMA_PATH.exists():
        print(
            f"{SCHEMA_PATH} does not exist.\n"
            "Run: python -m cra_controls.schema_gen --write",
            file=sys.stderr,
        )
        return 1

    if SCHEMA_PATH.read_text(encoding="utf-8") != current:
        print(
            f"{SCHEMA_PATH} is out of date with the models.\n"
            "Run: python -m cra_controls.schema_gen --write",
            file=sys.stderr,
        )
        return 1

    print(f"{SCHEMA_PATH} is current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
