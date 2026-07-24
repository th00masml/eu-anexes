"""The CWE mappings carry two gates that must not weaken to warnings:

* a CWE name must match the pinned MITRE reference (the citation gate, for mappings), and
* coverage must be exhaustive within scope (no silent gaps).
"""

from __future__ import annotations

import copy

import pytest
from pydantic import ValidationError

from cra_controls.data import load_all
from cra_controls.mappings import (
    CweMappingFile,
    check,
    in_scope_requirement_ids,
    load_mappings,
    load_reference,
)


@pytest.fixture(scope="module")
def doc() -> CweMappingFile:
    return load_mappings()


# ---------------------------------------------------------------------------
# The file is sound as committed
# ---------------------------------------------------------------------------


def test_committed_mappings_pass_every_check() -> None:
    assert check() == []


def test_every_referenced_requirement_exists(doc: CweMappingFile) -> None:
    catalogue_ids = {r.id for c in load_all() for r in c.requirements}
    for entry in [*doc.mappings, *doc.unmapped]:
        assert entry.requirement_id in catalogue_ids, entry.requirement_id


# ---------------------------------------------------------------------------
# Gate 1: CWE names agree with the pinned MITRE reference
# ---------------------------------------------------------------------------


def test_every_cwe_name_matches_the_reference(doc: CweMappingFile) -> None:
    names = load_reference()
    for m in doc.mappings:
        assert m.cwe in names, f"{m.cwe} missing from cwe-reference.json"
        assert m.cwe_name == names[m.cwe], m.cwe


def test_a_wrong_cwe_name_is_reported() -> None:
    doc = load_mappings()
    doc.mappings[0].cwe_name = "Something MITRE never called it"
    problems = check(doc)
    assert any("disagrees with MITRE" in p for p in problems)


def test_a_cwe_absent_from_the_reference_is_reported() -> None:
    doc = load_mappings()
    doc.mappings[0].cwe = "CWE-99999"
    problems = check(doc)
    assert any("not in cwe-reference.json" in p for p in problems)


def test_reference_carries_provenance() -> None:
    import json

    from cra_controls.mappings import REFERENCE_PATH

    data = json.loads(REFERENCE_PATH.read_text(encoding="utf-8"))
    prov = data["_provenance"]
    assert prov["source"] == "MITRE CWE List"
    assert prov["version"]
    assert prov["view"]
    assert prov["url"].startswith("https://cwe.mitre.org/")


# ---------------------------------------------------------------------------
# Gate 2: exhaustive coverage within scope
# ---------------------------------------------------------------------------


def test_every_in_scope_requirement_is_mapped_or_unmapped(doc: CweMappingFile) -> None:
    covered = {m.requirement_id for m in doc.mappings} | {u.requirement_id for u in doc.unmapped}
    assert in_scope_requirement_ids() <= covered


def test_scope_is_annex_i_and_annex_ii_is_excluded(doc: CweMappingFile) -> None:
    assert doc.scope.annexes == ["I"]
    assert "II" in doc.scope.excluded.annexes
    assert doc.scope.excluded.reason


def test_annex_ii_requirements_are_out_of_scope(doc: CweMappingFile) -> None:
    """Annex II is excluded as a class, so no Annex II id should appear at all."""
    referenced = {m.requirement_id for m in doc.mappings} | {u.requirement_id for u in doc.unmapped}
    assert not any(rid.startswith("CRA-A2-") for rid in referenced)


def test_a_missing_in_scope_requirement_is_reported() -> None:
    doc = load_mappings()
    doc.mappings = [m for m in doc.mappings if m.requirement_id != "CRA-A1-P1-01"]
    doc.unmapped = [u for u in doc.unmapped if u.requirement_id != "CRA-A1-P1-01"]
    problems = check(doc)
    assert any("neither mapped nor marked unmapped" in p for p in problems)
    assert any("CRA-A1-P1-01" in p for p in problems)


# ---------------------------------------------------------------------------
# Model rules
# ---------------------------------------------------------------------------


def test_confidence_is_constrained(doc: CweMappingFile) -> None:
    for m in doc.mappings:
        assert m.confidence in {"high", "medium", "low"}


def test_high_confidence_is_reserved(doc: CweMappingFile) -> None:
    """A mapping is an interpretation of an interpretation, so 'high' should be the minority."""
    high = sum(1 for m in doc.mappings if m.confidence == "high")
    assert high < len(doc.mappings) / 2


def test_low_confidence_mappings_are_kept_not_deleted(doc: CweMappingFile) -> None:
    """The README convention: a weak mapping labelled weak is more useful than a silent gap."""
    assert any(m.confidence == "low" for m in doc.mappings)


def test_a_requirement_cannot_be_both_mapped_and_unmapped() -> None:
    doc = load_mappings()
    data = doc.model_dump()
    data["unmapped"].append({"requirement_id": data["mappings"][0]["requirement_id"],
                             "reason": "contradiction"})
    with pytest.raises(ValidationError, match="both mapped and listed as unmapped"):
        CweMappingFile.model_validate(data)


def test_duplicate_cwe_for_one_requirement_is_rejected() -> None:
    doc = load_mappings()
    data = doc.model_dump()
    data["mappings"].append(copy.deepcopy(data["mappings"][0]))
    with pytest.raises(ValidationError, match="duplicate mapping"):
        CweMappingFile.model_validate(data)


def test_malformed_cwe_id_is_rejected() -> None:
    doc = load_mappings()
    data = doc.model_dump()
    data["mappings"][0]["cwe"] = "CWE-abc"
    with pytest.raises(ValidationError):
        CweMappingFile.model_validate(data)


def test_unknown_field_is_rejected() -> None:
    doc = load_mappings()
    data = doc.model_dump()
    data["mappings"][0]["capec"] = "CAPEC-100"
    with pytest.raises(ValidationError):
        CweMappingFile.model_validate(data)


# ---------------------------------------------------------------------------
# The honest finding: Part II is process, not weakness
# ---------------------------------------------------------------------------


def test_part_ii_is_almost_entirely_unmapped(doc: CweMappingFile) -> None:
    """Only the SBOM point maps to CWE, and only to what it detects; the rest are process."""
    p2 = "CRA-A1-P2-"
    p2_mapped = {m.requirement_id for m in doc.mappings if m.requirement_id.startswith(p2)}
    p2_unmapped = {u.requirement_id for u in doc.unmapped if u.requirement_id.startswith(p2)}
    assert p2_mapped == {"CRA-A1-P2-01"}
    assert len(p2_unmapped) == 7


def test_sbom_mapping_is_low_confidence_and_explained(doc: CweMappingFile) -> None:
    sbom = [m for m in doc.mappings if m.requirement_id == "CRA-A1-P2-01"]
    assert sbom
    for m in sbom:
        assert m.confidence == "low"
        assert "surface" in m.rationale or "detect" in m.rationale
