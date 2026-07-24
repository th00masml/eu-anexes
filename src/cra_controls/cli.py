"""Command line interface.

    cra-controls list --part=II --automatable
    cra-controls list --annex=II --format=ids
    cra-controls export --format=oscal > catalog.json
    cra-controls validate catalogue/annex-i.yaml
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys

from cra_controls.data import load_all
from cra_controls.export_json import DIST_PATH as JSON_PATH
from cra_controls.export_json import render as render_json_bundle
from cra_controls.export_oscal import DIST_PATH as OSCAL_PATH
from cra_controls.export_oscal import render as render_oscal
from cra_controls.mappings import check as check_mappings
from cra_controls.mappings import load_mappings
from cra_controls.models import Requirement
from cra_controls.validate import main as validate_main

#: Each committed export format: how to render it and where it lives.
_EXPORTS = {
    "oscal": (render_oscal, OSCAL_PATH),
    "json": (render_json_bundle, JSON_PATH),
}

NOTICE = (
    "This catalogue is a structured reading aid for Regulation (EU) 2024/2847. "
    "It is not legal advice and not a conformity assessment. See DISCLAIMER.md."
)


def select(args: argparse.Namespace) -> list[Requirement]:
    records = [r for catalogue in load_all() for r in catalogue.requirements]

    if args.annex:
        records = [r for r in records if r.annex.value == args.annex.upper()]
    if args.part:
        want = args.part.upper()
        records = [r for r in records if r.part is not None and r.part.value == want]
    if args.type:
        records = [r for r in records if r.type.value == args.type]
    if args.status:
        records = [r for r in records if r.status.value == args.status]

    verifiability = args.verifiability
    if args.automatable:
        verifiability = "automatable"
    if verifiability:
        records = [r for r in records if r.verifiability.value == verifiability]

    return sorted(records, key=lambda r: r.id)


def render_table(records: list[Requirement], full: bool) -> str:
    if not records:
        return "no requirements match those filters"

    width = shutil.get_terminal_size((100, 24)).columns
    id_width = max(len(r.id) for r in records)
    verif_width = max(len(r.verifiability.value) for r in records)
    text_width = max(20, width - id_width - verif_width - 4)

    lines = []
    for record in records:
        text = record.citation.en
        if not full and len(text) > text_width:
            text = text[: text_width - 3].rstrip() + "..."
        lines.append(
            f"{record.id:<{id_width}}  {record.verifiability.value:<{verif_width}}  {text}"
        )

    drafts = [r.id for r in records if r.status.value == "draft"]
    lines.append("")
    lines.append(f"{len(records)} requirement(s)")
    if drafts:
        lines.append(
            f"WARNING: {len(drafts)} of these are DRAFT and unverified against the "
            f"Official Journal: {', '.join(drafts)}"
        )
    lines.append(NOTICE)
    return "\n".join(lines)


def render_json(records: list[Requirement]) -> str:
    return json.dumps(
        [json.loads(r.model_dump_json()) for r in records],
        indent=2,
        ensure_ascii=False,
    )


def cmd_list(args: argparse.Namespace) -> int:
    records = select(args)
    if args.format == "ids":
        print("\n".join(r.id for r in records))
    elif args.format == "json":
        print(render_json(records))
    else:
        print(render_table(records, args.full))
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    if args.format == "all" and not (args.write or args.check):
        print(
            "--format=all writes or checks every export; it needs --write or --check "
            "(streaming two documents to stdout would not be valid JSON).",
            file=sys.stderr,
        )
        return 2

    formats = list(_EXPORTS) if args.format == "all" else [args.format]

    failed = False
    for fmt in formats:
        render, path = _EXPORTS[fmt]
        current = render()

        if args.write:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(current, encoding="utf-8", newline="\n")
            print(f"wrote {path}", file=sys.stderr)
        elif args.check:
            if not path.exists():
                print(
                    f"{path} does not exist.\n"
                    f"Run: cra-controls export --format={fmt} --write",
                    file=sys.stderr,
                )
                failed = True
            elif path.read_text(encoding="utf-8") != current:
                print(
                    f"{path} is out of date with the catalogue.\n"
                    f"Run: cra-controls export --format={fmt} --write",
                    file=sys.stderr,
                )
                failed = True
            else:
                print(f"{path} is current", file=sys.stderr)
        else:
            sys.stdout.write(current)

    return 1 if failed else 0


def cmd_mappings(args: argparse.Namespace) -> int:
    problems = check_mappings()
    if problems:
        print("mapping file has problems:", file=sys.stderr)
        for problem in problems:
            print(f"  {problem}", file=sys.stderr)
        return 1

    doc = load_mappings()
    if args.requirement:
        # Subpoint letters are lowercase (CRA-A1-P1-02e), so match case-insensitively without
        # upper-casing the whole id, which would corrupt the letter.
        want = args.requirement
        rows = [m for m in doc.mappings if m.requirement_id.lower() == want.lower()]
        unmapped = [u for u in doc.unmapped if u.requirement_id.lower() == want.lower()]
        if not rows and unmapped:
            print(f"{unmapped[0].requirement_id}: no CWE mapping — {unmapped[0].reason}")
            return 0
        if not rows:
            print(f"{want}: no mapping entry for that requirement")
            return 0
    else:
        rows = doc.mappings

    for m in rows:
        print(f"{m.requirement_id}  {m.cwe:<9} {m.confidence:<6} {m.cwe_name}")
    print()
    print(f"{len(doc.mappings)} mappings, {len(doc.unmapped)} requirements explicitly unmapped")
    print(NOTICE)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cra-controls",
        description="Annex I of the Cyber Resilience Act as a machine-readable catalogue. "
        "Not legal advice; not a conformity assessment.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    lst = sub.add_parser("list", help="list requirements")
    lst.add_argument("--annex", help="filter by annex, e.g. I or II")
    lst.add_argument("--part", help="filter by part within the annex, e.g. I or II")
    lst.add_argument(
        "--type",
        choices=["product-property", "vulnerability-handling", "user-information"],
    )
    lst.add_argument("--verifiability", choices=["automatable", "manual", "documentary"])
    lst.add_argument(
        "--automatable",
        action="store_true",
        help="shorthand for --verifiability=automatable",
    )
    lst.add_argument("--status", choices=["draft", "verified", "withdrawn"])
    lst.add_argument("--format", choices=["table", "ids", "json"], default="table")
    lst.add_argument("--full", action="store_true", help="do not truncate citation text")
    lst.set_defaults(func=cmd_list)

    exp = sub.add_parser("export", help="export the catalogue")
    exp.add_argument("--format", choices=["oscal", "json", "all"], default="oscal")
    mode = exp.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="write the export(s) into dist/")
    mode.add_argument("--check", action="store_true", help="fail if a committed export is stale")
    exp.set_defaults(func=cmd_export)

    mp = sub.add_parser("mappings", help="show or check the CWE mappings")
    mp.add_argument("--requirement", help="show mappings for one requirement id")
    mp.set_defaults(func=cmd_mappings)

    val = sub.add_parser("validate", help="validate catalogue files")
    val.add_argument("paths", nargs="+")
    val.set_defaults(func=None)

    return parser


def main(argv: list[str] | None = None) -> int:
    # The catalogue carries Polish text, and the exports are byte-defined with '\n' endings.
    # On Windows, stdout otherwise defaults to the ANSI code page (which turns Polish letters
    # into '?') and translates '\n' to '\r\n' on write (which would corrupt a redirected export
    # byte-for-byte). Force UTF-8 and disable newline translation so `export > file` is exact.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="")

    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "validate":
        return validate_main([str(p) for p in args.paths])
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
