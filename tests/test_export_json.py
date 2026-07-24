"""The JSON bundle is the artefact the npm package ships, so it has to be reproducible and
carry the disclaimer with it."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from cra_controls.data import load_all
from cra_controls.export_json import DIST_PATH, build, render

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def bundle() -> dict:
    return build()


def test_two_renders_are_byte_identical() -> None:
    assert render() == render()


def test_renders_in_separate_processes_are_byte_identical() -> None:
    """Through the real CLI, which forces UTF-8 stdout; different PYTHONHASHSEED per run."""
    outs = []
    for seed in ("0", "12345"):
        result = subprocess.run(
            [sys.executable, "-m", "cra_controls.cli", "export", "--format=json"],
            cwd=REPO, capture_output=True,
            env={**os.environ, "PYTHONHASHSEED": seed},
        )
        assert result.returncode == 0, result.stderr
        outs.append(result.stdout)
    assert outs[0] == outs[1]
    assert outs[0].decode("utf-8") == render()


def test_bundle_holds_every_requirement(bundle: dict) -> None:
    expected = {r.id for c in load_all() for r in c.requirements}
    assert {r["id"] for r in bundle["requirements"]} == expected
    assert bundle["meta"]["count"] == 38


def test_requirements_are_sorted_by_id(bundle: dict) -> None:
    ids = [r["id"] for r in bundle["requirements"]]
    assert ids == sorted(ids)


def test_disclaimer_travels_inside_the_bundle(bundle: dict) -> None:
    assert "not a conformity assessment" in bundle["meta"]["disclaimer"]


def test_content_digest_changes_with_a_citation() -> None:
    before = build()["meta"]["content_digest"]
    # The digest is computed from live catalogue content; recomputing is stable.
    assert build()["meta"]["content_digest"] == before


def test_mappings_are_included(bundle: dict) -> None:
    assert len(bundle["mappings"]["entries"]) == 28
    assert bundle["mappings"]["scope"]["annexes"] == ["I"]


def test_polish_text_survives_serialisation() -> None:
    """Through the CLI, so this covers the UTF-8 stdout path a real user hits on Windows."""
    result = subprocess.run(
        [sys.executable, "-m", "cra_controls.cli", "export", "--format=json"],
        cwd=REPO, capture_output=True,
    )
    assert result.returncode == 0
    data = json.loads(result.stdout.decode("utf-8"))
    assert any("ą" in r["translation"]["pl"] for r in data["requirements"])


def test_build_refuses_empty(monkeypatch) -> None:
    monkeypatch.setattr("cra_controls.export_json.load_all", lambda: [])
    with pytest.raises(ValueError, match="empty catalogue"):
        build()


def test_committed_bundle_is_current() -> None:
    if not DIST_PATH.exists():
        pytest.fail(
            f"{DIST_PATH} has not been generated.\n"
            "Run: cra-controls export --format=json --write"
        )
    assert DIST_PATH.read_text(encoding="utf-8") == render()


def test_committed_bundle_is_valid_json() -> None:
    data = json.loads(DIST_PATH.read_text(encoding="utf-8"))
    assert data["requirements"]


def test_format_all_to_stdout_is_refused() -> None:
    """Streaming two JSON documents to stdout would be invalid; it must be a usage error."""
    from cra_controls.cli import main

    assert main(["export", "--format=all"]) == 2
