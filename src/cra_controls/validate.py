"""Validate catalogue YAML files against the record model.

    python -m cra_controls.validate catalogue/annex-i.yaml catalogue/annex-ii.yaml

Exit codes:

    0   every file is valid
    1   at least one file failed validation
    2   usage error, or a file could not be read or parsed as YAML
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml
from pydantic import ValidationError

from cra_controls.models import Catalogue

EXIT_OK = 0
EXIT_INVALID = 1
EXIT_USAGE = 2


def load(path: Path) -> Catalogue:
    """Load and validate one catalogue file. Raises ValidationError if invalid."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if raw is None:
        raw = {}
    return Catalogue.model_validate(raw)


def _report(path: Path, error: ValidationError) -> None:
    print(f"FAIL {path}", file=sys.stderr)
    for err in error.errors():
        location = ".".join(str(part) for part in err["loc"]) or "<root>"
        print(f"  {location}: {err['msg']}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate CRA catalogue files.")
    parser.add_argument("paths", nargs="+", type=Path, help="catalogue YAML files")
    args = parser.parse_args(argv)

    failed = False
    for path in args.paths:
        if not path.is_file():
            print(f"not a file: {path}", file=sys.stderr)
            return EXIT_USAGE
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as exc:
            print(f"cannot read {path}: {exc}", file=sys.stderr)
            return EXIT_USAGE

        try:
            catalogue = Catalogue.model_validate(raw if raw is not None else {})
        except ValidationError as exc:
            _report(path, exc)
            failed = True
            continue

        drafts = sum(1 for r in catalogue.requirements if r.status.value == "draft")
        print(
            f"OK   {path}: Annex {catalogue.annex.value}, "
            f"{len(catalogue.requirements)} record(s), {drafts} draft"
        )

    return EXIT_INVALID if failed else EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
