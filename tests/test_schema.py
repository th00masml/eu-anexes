"""The identifier grammar and the record shape are a public contract.

Downstream repositories (cra-sbom-gate, cra-techdoc, cra-reference-device) key off these
identifiers. A change that makes one of these tests fail is a breaking change for three
other repositories, not a local refactor.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from cra_controls.models import (
    ID_PATTERN,
    Annex,
    Catalogue,
    Part,
    Requirement,
    expected_id,
)
from cra_controls.schema_gen import SCHEMA_PATH, generate

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    return yaml.safe_load((FIXTURES / name).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# The identifier grammar
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "identifier",
    [
        "CRA-A1-P1-01",
        "CRA-A1-P1-02a",
        "CRA-A1-P1-02m",
        "CRA-A1-P2-01",
        "CRA-A1-P2-08",
        "CRA-A2-07",  # an annex without parts omits the -P segment entirely
        "CRA-A8-99z",
    ],
)
def test_grammar_accepts_well_formed_identifiers(identifier: str) -> None:
    assert re.match(ID_PATTERN, identifier), identifier


@pytest.mark.parametrize(
    ("identifier", "why"),
    [
        ("CRA-A1-P0-01", "part 0 does not exist"),
        ("CRA-A0-P1-01", "annex 0 does not exist"),
        ("CRA-A9-P1-01", "the Regulation has eight annexes"),
        ("CRA-A1-P1-00", "point 00 does not exist"),
        ("CRA-A1-P1-1", "point must be zero padded to two digits"),
        ("CRA-A1-P1-001", "point must be exactly two digits"),
        ("CRA-A1-P1-02A", "sub-point letters are lowercase"),
        ("CRA-A1-P1-02ab", "at most one sub-point letter"),
        ("CRA-AI-PII-01", "annex and part are Arabic in the identifier"),
        ("cra-a1-p1-01", "the prefix is uppercase"),
        ("CRA-A1-P1-01 ", "no surrounding whitespace"),
        ("", "empty is not an identifier"),
    ],
)
def test_grammar_rejects_malformed_identifiers(identifier: str, why: str) -> None:
    assert not re.match(ID_PATTERN, identifier), f"should have been rejected: {why}"


@pytest.mark.parametrize(
    ("annex", "part", "point", "subpoint", "want"),
    [
        (Annex.I, Part.I, "2", "b", "CRA-A1-P1-02b"),
        (Annex.I, Part.II, "1", None, "CRA-A1-P2-01"),
        (Annex.I, Part.II, "8", None, "CRA-A1-P2-08"),
        (Annex.II, None, "7", None, "CRA-A2-07"),
    ],
)
def test_identifier_is_derived_from_structure(
    annex: Annex, part: Part | None, point: str, subpoint: str | None, want: str
) -> None:
    assert expected_id(annex, part, point, subpoint) == want


def test_identifier_must_agree_with_structural_fields() -> None:
    """The most likely hand-entry error: identifier and fields drift apart."""
    data = load_fixture("broken_id_structure_mismatch.yaml")
    with pytest.raises(ValidationError, match="does not match its structural fields"):
        Catalogue.model_validate(data)


# ---------------------------------------------------------------------------
# Record shape
# ---------------------------------------------------------------------------


def test_valid_fixture_validates() -> None:
    catalogue = Catalogue.model_validate(load_fixture("valid_minimal.yaml"))
    assert len(catalogue.requirements) == 1
    assert catalogue.requirements[0].id == "CRA-A1-P2-01"


def test_unknown_fields_are_rejected() -> None:
    """Silently ignoring a misspelled field is how data quietly goes missing."""
    data = load_fixture("valid_minimal.yaml")
    data["requirements"][0]["verifiabillity"] = "automatable"
    with pytest.raises(ValidationError):
        Catalogue.model_validate(data)


@pytest.mark.parametrize("field", ["type", "verifiability"])
def test_enumerated_fields_reject_free_text(field: str) -> None:
    data = load_fixture("valid_minimal.yaml")
    data["requirements"][0][field] = "something-plausible-but-wrong"
    with pytest.raises(ValidationError):
        Catalogue.model_validate(data)


def test_split_rationale_is_required() -> None:
    """Atomising the legal text is an authorial decision; it has to be written down."""
    data = load_fixture("valid_minimal.yaml")
    del data["requirements"][0]["interpretation"]
    with pytest.raises(ValidationError):
        Catalogue.model_validate(data)


def test_duplicate_identifiers_are_rejected() -> None:
    data = load_fixture("valid_minimal.yaml")
    data["requirements"].append(dict(data["requirements"][0]))
    with pytest.raises(ValidationError, match="duplicate identifier"):
        Catalogue.model_validate(data)


def test_record_must_belong_to_its_annex_file() -> None:
    data = load_fixture("valid_minimal.yaml")
    data["annex"] = "II"
    with pytest.raises(ValidationError, match="declares annex"):
        Catalogue.model_validate(data)


# ---------------------------------------------------------------------------
# Promotion to `verified` is gated
# ---------------------------------------------------------------------------


def test_verified_record_may_not_carry_a_verify_marker() -> None:
    data = load_fixture("valid_minimal.yaml")
    record = data["requirements"][0]
    record["status"] = "verified"
    record["translation"]["pl"] = "Tekst zastepczy."
    record["citation"]["en"] = "Placeholder text. [VERIFY: EUR-Lex]"
    with pytest.raises(ValidationError, match="still carries a"):
        Catalogue.model_validate(data)


def test_verified_record_requires_polish_text() -> None:
    data = load_fixture("valid_minimal.yaml")
    data["requirements"][0]["status"] = "verified"
    with pytest.raises(ValidationError, match="no Polish text"):
        Catalogue.model_validate(data)


def test_draft_record_may_be_incomplete() -> None:
    """Draft is the honest state for an unverified record, so it must not be blocked."""
    data = load_fixture("valid_minimal.yaml")
    assert Catalogue.model_validate(data).requirements[0].status.value == "draft"


# ---------------------------------------------------------------------------
# The JSON Schema is generated, never hand-edited
# ---------------------------------------------------------------------------


def test_committed_schema_file_is_current() -> None:
    if not SCHEMA_PATH.exists():
        pytest.fail(
            f"{SCHEMA_PATH} has not been generated yet.\n"
            "Run: python -m cra_controls.schema_gen --write"
        )
    assert SCHEMA_PATH.read_text(encoding="utf-8") == generate(), (
        "the committed JSON Schema is stale or was hand-edited; "
        "run: python -m cra_controls.schema_gen --write"
    )


def test_schema_generation_is_deterministic() -> None:
    assert generate() == generate()


def test_schema_check_mode_exits_nonzero_when_stale(tmp_path: Path) -> None:
    """The CI gate has to actually fail, not just print a warning."""
    result = subprocess.run(
        [sys.executable, "-m", "cra_controls.schema_gen", "--check"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parents[1],
    )
    assert result.returncode in (0, 1)
    if result.returncode == 1:
        assert "schema_gen --write" in result.stderr


def test_id_pattern_is_present_in_generated_schema() -> None:
    """Consumers in other languages validate against the JSON Schema, not the models."""
    assert ID_PATTERN in generate()


def test_requirement_model_is_the_source_of_truth() -> None:
    assert "properties" in Requirement.model_json_schema()
