"""The shape of the catalogue is a contract with three downstream repositories.

cra-sbom-gate pins rules to `CRA-A1-P2-01`. cra-reference-device names its executable tests
after Annex I Part I identifiers. cra-techdoc renders Annex II as user information. A record
silently dropped in a refactor would surface as a dangling reference in somebody else's CI,
so the expected identifiers are written out here in full rather than counted.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from cra_controls.models import Catalogue, Status

CATALOGUE_DIR = Path(__file__).resolve().parents[1] / "catalogue"

# Confirmed against the Official Journal.
PART_I_IDS = ["CRA-A1-P1-01", "CRA-A1-P1-02"] + [f"CRA-A1-P1-02{c}" for c in "abcdefghijklm"]
PART_II_IDS = [f"CRA-A1-P2-{n:02d}" for n in range(1, 9)]
ANNEX_II_IDS = [f"CRA-A2-{n:02d}" for n in range(1, 10)] + [f"CRA-A2-08{c}" for c in "abcdef"]


def load(name: str) -> Catalogue:
    path = CATALOGUE_DIR / name
    return Catalogue.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


@pytest.fixture(scope="module")
def annex_i() -> Catalogue:
    return load("annex-i.yaml")


@pytest.fixture(scope="module")
def annex_ii() -> Catalogue:
    return load("annex-ii.yaml")


# ---------------------------------------------------------------------------
# Completeness
# ---------------------------------------------------------------------------


def test_annex_i_holds_exactly_the_expected_identifiers(annex_i: Catalogue) -> None:
    assert sorted(r.id for r in annex_i.requirements) == sorted(PART_I_IDS + PART_II_IDS)


def test_annex_ii_holds_exactly_the_expected_identifiers(annex_ii: Catalogue) -> None:
    assert sorted(r.id for r in annex_ii.requirements) == sorted(ANNEX_II_IDS)


def test_part_i_has_thirteen_sub_points(annex_i: Catalogue) -> None:
    """(a) through (m). Getting this wrong by one is the easiest error to miss."""
    subs = [r for r in annex_i.requirements if r.id.startswith("CRA-A1-P1-02") and r.subpoint]
    assert len(subs) == 13
    assert sorted(r.subpoint for r in subs) == list("abcdefghijklm")


def test_annex_ii_point_eight_has_six_sub_points(annex_ii: Catalogue) -> None:
    subs = [r for r in annex_ii.requirements if r.subpoint]
    assert sorted(r.subpoint for r in subs) == list("abcdef")
    assert all(r.point == "8" for r in subs)


# ---------------------------------------------------------------------------
# Typing and language coverage
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("prefix", "expected_type"),
    [
        ("CRA-A1-P1-", "product-property"),
        ("CRA-A1-P2-", "vulnerability-handling"),
    ],
)
def test_annex_i_records_are_typed_by_part(
    annex_i: Catalogue, prefix: str, expected_type: str
) -> None:
    for record in annex_i.requirements:
        if record.id.startswith(prefix):
            assert record.type.value == expected_type, record.id


def test_annex_ii_records_are_user_information(annex_ii: Catalogue) -> None:
    for record in annex_ii.requirements:
        assert record.type.value == "user-information", record.id


def test_every_record_carries_both_language_versions(
    annex_i: Catalogue, annex_ii: Catalogue
) -> None:
    """The Polish text comes from the official PL language version, never a translation."""
    for catalogue in (annex_i, annex_ii):
        for record in catalogue.requirements:
            assert record.citation.en.strip(), record.id
            assert record.translation.pl, f"{record.id} has no Polish text"


def test_no_verified_record_carries_an_unresolved_marker(
    annex_i: Catalogue, annex_ii: Catalogue
) -> None:
    """A [VERIFY] marker in a citation and a `verified` status contradict each other.

    The model already refuses the combination; asserting it here too means loosening the model
    alone is not enough to let a contradiction through.
    """
    for catalogue in (annex_i, annex_ii):
        for record in catalogue.requirements:
            if record.status is Status.VERIFIED:
                assert "[VERIFY" not in record.citation.en, record.id


# ---------------------------------------------------------------------------
# Chapeaux: introductory clauses that govern a list of sub-points
# ---------------------------------------------------------------------------


def test_part_i_chapeau_is_kept_as_its_own_record(annex_i: Catalogue) -> None:
    """Dropping it would lose 'where applicable' and the Article 13(2) condition, which
    qualify all thirteen sub-points."""
    chapeau = next(r for r in annex_i.requirements if r.id == "CRA-A1-P1-02")
    assert "cybersecurity risk assessment" in chapeau.citation.en
    assert "where applicable" in chapeau.citation.en
    assert chapeau.subpoint is None


def test_annex_ii_chapeau_is_kept_as_its_own_record(annex_ii: Catalogue) -> None:
    chapeau = next(r for r in annex_ii.requirements if r.id == "CRA-A2-08")
    assert "detailed instructions" in chapeau.citation.en
    assert chapeau.subpoint is None


def test_sub_points_name_their_chapeau(annex_i: Catalogue, annex_ii: Catalogue) -> None:
    for record in annex_i.requirements:
        if record.subpoint:
            assert "CRA-A1-P1-02" in record.interpretation.split_rationale, record.id
    for record in annex_ii.requirements:
        if record.subpoint:
            assert "CRA-A2-08" in record.interpretation.split_rationale, record.id


# ---------------------------------------------------------------------------
# Anchors other repositories depend on
# ---------------------------------------------------------------------------


def test_sbom_requirement_is_where_cra_sbom_gate_expects_it(annex_i: Catalogue) -> None:
    sbom = next(r for r in annex_i.requirements if r.id == "CRA-A1-P2-01")
    assert "software bill of materials" in sbom.citation.en
    assert "at the very least the top-level dependencies" in sbom.citation.en
    assert sbom.verifiability.value == "automatable"


@pytest.mark.parametrize(
    ("identifier", "topic"),
    [
        ("CRA-A1-P1-02b", "secure by default"),
        ("CRA-A1-P1-02c", "security updates"),
        ("CRA-A1-P1-02e", "confidentiality"),
        ("CRA-A1-P1-02l", "security event logging"),
    ],
)
def test_reference_device_test_targets_are_automatable(
    annex_i: Catalogue, identifier: str, topic: str
) -> None:
    """cra-reference-device turns these four into executable tests, so the catalogue has to
    agree that they are machine-checkable at all."""
    record = next(r for r in annex_i.requirements if r.id == identifier)
    assert record.verifiability.value == "automatable", f"{identifier} ({topic})"


def test_annex_ii_cross_reference_to_annex_i_is_recorded(annex_ii: Catalogue) -> None:
    """Annex II point 8(e) cites 'Part I, point (2)(c), of Annex I' -- the Act's own phrasing,
    and the reason the identifier grammar mirrors that hierarchy."""
    record = next(r for r in annex_ii.requirements if r.id == "CRA-A2-08e")
    assert "Annex I" in record.citation.en
    assert any("CRA-A1-P1-02c" in q for q in record.interpretation.open_questions)


# ---------------------------------------------------------------------------
# Interpretation is recorded, not inherited silently
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "identifier",
    [
        "CRA-A1-P1-02b",  # "secure by default configuration" -- no technical threshold
        "CRA-A1-P1-02c",  # "appropriate timeframe" -- not quantified
        "CRA-A1-P1-02e",  # "state of the art mechanisms" -- not enumerated
        "CRA-A1-P1-02h",  # "essential and basic functions" -- undefined
        "CRA-A1-P1-02j",  # "limit attack surfaces" -- no measurable target
        "CRA-A1-P2-01",   # "top-level dependencies" -- no technical definition
        "CRA-A1-P2-02",   # "without delay" -- no threshold
    ],
)
def test_undefined_terms_have_an_open_question(annex_i: Catalogue, identifier: str) -> None:
    record = next(r for r in annex_i.requirements if r.id == identifier)
    assert record.interpretation.open_questions, f"{identifier} records no open question"
