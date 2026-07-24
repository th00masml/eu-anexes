"""The CLI is the demo. If `list` does not work, nobody gets as far as the catalogue."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from cra_controls.cli import main

REPO = Path(__file__).resolve().parents[1]


def run(capsys, *argv: str) -> str:
    assert main(list(argv)) == 0
    return capsys.readouterr().out


def test_list_returns_every_requirement(capsys) -> None:
    ids = run(capsys, "list", "--format=ids").split()
    assert len(ids) == 38, "23 in Annex I plus 15 in Annex II"


def test_the_documented_demo_command_works(capsys) -> None:
    """`cra-controls list --part=II --automatable` is the 60-second demo in the README.

    The table truncates citations to the terminal width, which is why the full-text assertion
    below uses --full rather than reading the table.
    """
    out = run(capsys, "list", "--part=II", "--automatable")
    assert "CRA-A1-P2-01" in out
    assert "identify and document vulnerabilities" in out
    assert "2 requirement(s)" in out

    full = run(capsys, "list", "--part=II", "--automatable", "--full")
    assert "software bill of materials" in full


def test_filters_compose(capsys) -> None:
    ids = run(capsys, "list", "--annex=I", "--part=I", "--automatable", "--format=ids").split()
    assert ids
    assert all(i.startswith("CRA-A1-P1-") for i in ids)


def test_automatable_is_shorthand_for_verifiability(capsys) -> None:
    a = run(capsys, "list", "--automatable", "--format=ids")
    b = run(capsys, "list", "--verifiability=automatable", "--format=ids")
    assert a == b


def test_annex_filter_is_case_insensitive(capsys) -> None:
    assert run(capsys, "list", "--annex=ii", "--format=ids") == run(
        capsys, "list", "--annex=II", "--format=ids"
    )


def test_json_output_is_parseable_and_keeps_polish_text(capsys) -> None:
    records = json.loads(run(capsys, "list", "--annex=II", "--format=json"))
    assert len(records) == 15
    assert any("ą" in r["translation"]["pl"] for r in records)


def test_empty_result_is_not_an_error(capsys) -> None:
    """Annex II records are all documentary, so this filter legitimately matches nothing."""
    out = run(capsys, "list", "--annex=II", "--automatable")
    assert "no requirements match" in out


def test_output_carries_the_not_legal_advice_notice(capsys) -> None:
    assert "not a conformity assessment" in run(capsys, "list", "--part=II")


def test_truncation_is_disabled_by_full(capsys) -> None:
    long_record = "once a security update has been made available"
    assert long_record in run(capsys, "list", "--annex=I", "--part=II", "--full")


@pytest.mark.parametrize("bad", ["--type=nonsense", "--verifiability=nonsense", "--annex"])
def test_invalid_arguments_are_rejected(bad: str) -> None:
    with pytest.raises(SystemExit) as excinfo:
        main(["list", bad])
    assert excinfo.value.code == 2


def test_validate_subcommand_reports_the_documented_exit_codes() -> None:
    ok = subprocess.run(
        [sys.executable, "-m", "cra_controls.cli", "validate", "catalogue/annex-i.yaml"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert ok.returncode == 0

    broken = subprocess.run(
        [sys.executable, "-m", "cra_controls.cli", "validate",
         "tests/fixtures/broken_missing_citation.yaml"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert broken.returncode == 1

    missing = subprocess.run(
        [sys.executable, "-m", "cra_controls.cli", "validate", "no-such-file.yaml"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert missing.returncode == 2, "a missing file is a usage error, not a failed catalogue"


def test_stdout_is_utf8_so_redirected_output_is_not_mangled() -> None:
    """On Windows, stdout defaults to the ANSI code page and would replace Polish characters
    with '?' when redirected to a file -- corrupting citations silently."""
    result = subprocess.run(
        [sys.executable, "-m", "cra_controls.cli", "list", "--annex=II", "--format=json"],
        cwd=REPO, capture_output=True,
    )
    assert result.returncode == 0
    records = json.loads(result.stdout.decode("utf-8"))
    assert any("ą" in r["translation"]["pl"] for r in records)
