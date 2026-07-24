"""The OSCAL export is a published artefact, so it has to be reproducible.

A catalogue that emits a different file on every run cannot be diffed, cached, or gated in CI.
OSCAL asks for a `uuid` and a `last-modified` timestamp, both of which are non-deterministic if
generated the obvious way — so both are derived from the data, and these tests hold that line.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from cra_controls.data import load_all
from cra_controls.export_oscal import DIST_PATH, build, render
from cra_controls.models import Catalogue

REPO = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def catalog() -> dict:
    return build()["catalog"]


@pytest.fixture(scope="module")
def controls(catalog: dict) -> dict:
    return {c["id"]: c for g in catalog["groups"] for c in g["controls"]}


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------


def test_two_renders_are_byte_identical() -> None:
    assert render() == render()


def test_renders_in_separate_processes_are_byte_identical() -> None:
    """Different PYTHONHASHSEED per process. If any ordering leaked in from a set or an
    unsorted dict, this catches it and the in-process check would not."""
    script = (
        "import sys; from cra_controls.export_oscal import render; sys.stdout.write(render())"
    )
    outs = []
    for seed in ("0", "12345"):
        result = subprocess.run(
            [sys.executable, "-c", script],
            cwd=REPO,
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHONHASHSEED": seed},
        )
        assert result.returncode == 0, result.stderr
        outs.append(result.stdout)
    assert outs[0] == outs[1]


def test_last_modified_comes_from_the_data_not_the_clock(catalog: dict) -> None:
    latest = max(r.citation.retrieved for c in load_all() for r in c.requirements)
    assert catalog["metadata"]["last-modified"] == f"{latest.isoformat()}T00:00:00+00:00"


def test_uuid_is_stable_for_unchanged_content() -> None:
    assert build()["catalog"]["uuid"] == build()["catalog"]["uuid"]


def test_uuid_changes_when_a_citation_changes() -> None:
    """The UUID is a content fingerprint; a silently edited citation must not keep it."""
    original = load_all()
    before = build(original)["catalog"]["uuid"]

    mutated = copy.deepcopy(original)
    mutated[0].requirements[0].citation.en += " and something else"
    after = build(mutated)["catalog"]["uuid"]

    assert before != after


def test_export_refuses_an_empty_catalogue() -> None:
    empty = Catalogue.model_validate({"schema_version": 1, "annex": "I", "requirements": []})
    with pytest.raises(ValueError, match="empty catalogue"):
        build([empty])


# ---------------------------------------------------------------------------
# Content fidelity — the export must not alter quoted text
# ---------------------------------------------------------------------------


def test_every_requirement_appears_as_a_control(controls: dict) -> None:
    expected = {r.id for c in load_all() for r in c.requirements}
    assert set(controls) == expected
    assert len(controls) == 38


def test_identifiers_are_preserved_exactly(controls: dict) -> None:
    """Downstream repositories reference these strings. Re-casing them would break the contract."""
    assert "CRA-A1-P2-01" in controls
    assert "CRA-A1-P1-02m" in controls
    assert "CRA-A2-08e" in controls


def test_statement_prose_is_the_citation_verbatim(controls: dict) -> None:
    for catalogue in load_all():
        for record in catalogue.requirements:
            parts = controls[record.id]["parts"]
            en = next(p for p in parts if p["id"] == f"{record.id}_smt")
            assert en["prose"] == record.citation.en, record.id


def test_polish_text_is_carried_as_a_second_statement(controls: dict) -> None:
    for catalogue in load_all():
        for record in catalogue.requirements:
            parts = controls[record.id]["parts"]
            pl = next(p for p in parts if p["id"] == f"{record.id}_smt.pl")
            assert pl["prose"] == record.translation.pl, record.id
            assert {"name": "language", "ns": pl["props"][0]["ns"], "value": "pl"} in pl["props"]


# ---------------------------------------------------------------------------
# Editorial content must be distinguishable from the Act
# ---------------------------------------------------------------------------


def test_our_commentary_is_fenced_into_a_guidance_part(controls: dict) -> None:
    for identifier, control in controls.items():
        guidance = next(p for p in control["parts"] if p["name"] == "guidance")
        assert guidance["prose"].startswith("Editorial note, not part of the Regulation."), (
            identifier
        )
        marker = {"name": "editorial", "ns": guidance["props"][0]["ns"], "value": "true"}
        assert marker in guidance["props"], identifier


def test_no_statement_part_contains_our_commentary(controls: dict) -> None:
    """The one failure that would matter most: our reading leaking into quoted text."""
    for identifier, control in controls.items():
        for part in control["parts"]:
            if part["name"] == "statement":
                assert "Editorial note" not in part["prose"], identifier
                assert "[VERIFY" not in part["prose"], identifier


def test_cwe_links_are_present_and_labelled_editorial(controls: dict) -> None:
    """CWE links are our mapping, not the Act; the link text has to say so."""
    control = controls["CRA-A1-P1-02e"]
    assert "links" in control
    for link in control["links"]:
        assert link["rel"] == "related"
        assert link["href"].startswith("https://cwe.mitre.org/")
        assert "editorial mapping" in link["text"]
        assert "confidence:" in link["text"]


def test_process_requirements_carry_no_cwe_links(controls: dict) -> None:
    """A coordinated-disclosure policy is a process obligation, so it has no CWE link."""
    assert "links" not in controls["CRA-A1-P2-05"]


def test_derived_titles_are_flagged_as_derived(controls: dict) -> None:
    """The Act supplies no control titles, so ours are truncated from the statement. A consumer
    has to be able to tell that apart from quoted text."""
    for identifier, control in controls.items():
        marker = {
            "name": "title-derivation",
            "ns": _ns(control),
            "value": "truncated-from-statement",
        }
        assert marker in control["props"], identifier
        assert control["title"], identifier


def _ns(control: dict) -> str:
    return next(p["ns"] for p in control["props"] if "ns" in p)


# ---------------------------------------------------------------------------
# OSCAL shape and the committed artefact
# ---------------------------------------------------------------------------


def test_catalog_has_the_required_oscal_metadata(catalog: dict) -> None:
    meta = catalog["metadata"]
    assert meta["oscal-version"]
    assert meta["title"]
    assert meta["version"]
    assert catalog["uuid"]


def test_disclaimer_travels_with_the_export(catalog: dict) -> None:
    """The export leaves this repository; the disclaimer has to leave with it."""
    values = " ".join(p["value"] for p in catalog["metadata"]["props"])
    assert "not a conformity assessment" in values


def test_groups_follow_the_structure_of_the_act(catalog: dict) -> None:
    sizes = {g["id"]: len(g["controls"]) for g in catalog["groups"]}
    assert sizes == {"cra-a1-p1": 15, "cra-a1-p2": 8, "cra-a2": 15}


def test_committed_export_is_current() -> None:
    if not DIST_PATH.exists():
        pytest.fail(
            f"{DIST_PATH} has not been generated.\n"
            "Run: cra-controls export --format=oscal --write"
        )
    assert DIST_PATH.read_text(encoding="utf-8") == render(), (
        "the committed OSCAL export is stale; "
        "run: cra-controls export --format=oscal --write"
    )


def test_committed_export_is_valid_json() -> None:
    json.loads(DIST_PATH.read_text(encoding="utf-8"))


def test_export_check_mode_fails_on_a_stale_file(tmp_path: Path, monkeypatch) -> None:
    stale = tmp_path / "oscal-catalog.json"
    stale.write_text("{}", encoding="utf-8")

    import cra_controls.cli as cli

    monkeypatch.setitem(cli._EXPORTS, "oscal", (cli.render_oscal, stale))

    assert cli.main(["export", "--format=oscal", "--check"]) == 1


def test_fixture_catalogue_round_trips() -> None:
    """A minimal catalogue exports too — the exporter must not depend on the real content."""
    data = yaml.safe_load((FIXTURES / "valid_minimal.yaml").read_text(encoding="utf-8"))
    out = build([Catalogue.model_validate(data)])["catalog"]
    assert len(out["groups"]) == 1
    assert out["groups"][0]["controls"][0]["id"] == "CRA-A1-P2-01"
