"""The single most important test in this repository.

A requirement record without a traceable quotation is not a catalogue entry -- it is someone's
recollection of a legal text. The whole value of this repository is that every identifier
leads back to a specific sentence somebody can check.

A missing citation breaks the build. This is deliberate and must not be relaxed to a warning.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from cra_controls.models import Catalogue

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"
CATALOGUE_DIR = REPO_ROOT / "catalogue"


def load_fixture(name: str) -> dict:
    return yaml.safe_load((FIXTURES / name).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# The gate itself, proven against deliberately broken fixtures
# ---------------------------------------------------------------------------


def test_record_without_citation_is_rejected() -> None:
    with pytest.raises(ValidationError) as excinfo:
        Catalogue.model_validate(load_fixture("broken_missing_citation.yaml"))
    assert any("citation" in ".".join(str(p) for p in e["loc"]) for e in excinfo.value.errors())


def test_record_without_source_url_is_rejected() -> None:
    """Quoted text nobody can trace back is worse than no quotation at all."""
    with pytest.raises(ValidationError) as excinfo:
        Catalogue.model_validate(load_fixture("broken_missing_source_url.yaml"))
    assert any("source_url" in ".".join(str(p) for p in e["loc"]) for e in excinfo.value.errors())


def test_empty_citation_text_is_rejected() -> None:
    """A present-but-blank citation would pass a naive required-field check."""
    data = load_fixture("valid_minimal.yaml")
    data["requirements"][0]["citation"]["en"] = "   "
    with pytest.raises(ValidationError):
        Catalogue.model_validate(data)


def test_citation_needs_a_retrieval_date() -> None:
    """EUR-Lex content can change; a quotation without a date cannot be audited."""
    data = load_fixture("valid_minimal.yaml")
    del data["requirements"][0]["citation"]["retrieved"]
    with pytest.raises(ValidationError):
        Catalogue.model_validate(data)


def test_source_url_must_be_a_url() -> None:
    data = load_fixture("valid_minimal.yaml")
    data["requirements"][0]["citation"]["source_url"] = "see the Official Journal"
    with pytest.raises(ValidationError):
        Catalogue.model_validate(data)


def test_valid_record_passes_the_gate() -> None:
    catalogue = Catalogue.model_validate(load_fixture("valid_minimal.yaml"))
    record = catalogue.requirements[0]
    assert record.citation.en
    assert record.citation.source_url
    assert record.citation.retrieved


# ---------------------------------------------------------------------------
# The gate applied to the real catalogue
# ---------------------------------------------------------------------------


def catalogue_files() -> list[Path]:
    return sorted(CATALOGUE_DIR.glob("annex-*.yaml"))


def test_catalogue_directory_exists() -> None:
    assert CATALOGUE_DIR.is_dir(), f"missing catalogue directory: {CATALOGUE_DIR}"
    assert catalogue_files(), "no annex-*.yaml files found in catalogue/"


@pytest.mark.parametrize("path", catalogue_files(), ids=lambda p: p.name)
def test_catalogue_file_validates(path: Path) -> None:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    Catalogue.model_validate(raw if raw is not None else {})


@pytest.mark.parametrize("path", catalogue_files(), ids=lambda p: p.name)
def test_every_catalogue_record_has_a_citation(path: Path) -> None:
    """Belt and braces: the model enforces this, and so does an explicit sweep.

    The model could be loosened by accident during a refactor. This test states the rule in
    its own right, so loosening the model alone is not enough to let an uncited record in.
    """
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    for record in raw.get("requirements", []):
        identifier = record.get("id", "<no id>")
        citation = record.get("citation")
        assert citation, f"{path.name}: {identifier} has no citation block"
        assert str(citation.get("en", "")).strip(), (
            f"{path.name}: {identifier} has empty citation text"
        )
        assert citation.get("source_url"), f"{path.name}: {identifier} has no source_url"
        assert citation.get("retrieved"), f"{path.name}: {identifier} has no retrieval date"
