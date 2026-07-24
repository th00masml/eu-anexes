"""Model and validation for the CWE mapping file.

A mapping is an interpretation of an interpretation: the requirement record is already an
authorial split of the legal text, and the CWE link is a second judgement on top of it. So
`confidence: high` is rare, and low-confidence links are kept rather than deleted -- a weak
mapping labelled weak tells the next reader that somebody already looked.

Two invariants are enforced here and cannot be relaxed to warnings:

1. **Every CWE name matches the pinned reference.** `cwe-reference.json` carries the official
   MITRE names for exactly the CWEs used, with provenance. A name that disagrees with its
   number is the mapping equivalent of an uncited quotation.
2. **Coverage is exhaustive within scope.** Every in-scope requirement is either mapped or
   explicitly listed as unmapped. Annex II is out of scope as a class (CWE does not classify
   user information) and is excluded openly, not silently.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from cra_controls.data import load_all
from cra_controls.models import ID_PATTERN

CWE_PATTERN = r"^CWE-[1-9][0-9]{0,4}$"

RequirementRef = Annotated[str, StringConstraints(pattern=ID_PATTERN)]
CweRef = Annotated[str, StringConstraints(pattern=CWE_PATTERN)]
NonEmptyStr = Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]

def _mappings_dir() -> Path:
    """Packaged location first (inside the wheel), then the repository source tree."""
    packaged = Path(__file__).resolve().parent / "mappings"
    repo = Path(__file__).resolve().parents[2] / "mappings"
    for candidate in (packaged, repo):
        if (candidate / "cwe.yaml").is_file():
            return candidate
    return repo


MAPPINGS_PATH = _mappings_dir() / "cwe.yaml"
REFERENCE_PATH = _mappings_dir() / "cwe-reference.json"


class MappingEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requirement_id: RequirementRef
    cwe: CweRef
    cwe_name: NonEmptyStr = Field(
        description="Official MITRE name for the CWE; checked against cwe-reference.json."
    )
    confidence: str = Field(pattern=r"^(high|medium|low)$")
    rationale: NonEmptyStr = Field(description="One sentence: why this CWE is implicated.")


class UnmappedEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requirement_id: RequirementRef
    reason: NonEmptyStr


class ExcludedScope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    annexes: list[str]
    reason: NonEmptyStr


class Scope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    annexes: list[str]
    excluded: ExcludedScope


class ReferenceMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    view: str
    version: str
    retrieved: str


class CweMappingFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cwe_reference: ReferenceMeta
    scope: Scope
    mappings: list[MappingEntry]
    unmapped: list[UnmappedEntry]

    @model_validator(mode="after")
    def _no_requirement_is_both_mapped_and_unmapped(self) -> CweMappingFile:
        mapped = {m.requirement_id for m in self.mappings}
        unmapped = {u.requirement_id for u in self.unmapped}
        overlap = mapped & unmapped
        if overlap:
            raise ValueError(
                f"these requirements are both mapped and listed as unmapped: {sorted(overlap)}"
            )
        return self

    @model_validator(mode="after")
    def _no_duplicate_cwe_per_requirement(self) -> CweMappingFile:
        seen: set[tuple[str, str]] = set()
        for m in self.mappings:
            key = (m.requirement_id, m.cwe)
            if key in seen:
                raise ValueError(f"duplicate mapping {m.requirement_id} -> {m.cwe}")
            seen.add(key)
        return self


def load_reference() -> dict[str, str]:
    data = json.loads(REFERENCE_PATH.read_text(encoding="utf-8"))
    return data["names"]


def load_mappings() -> CweMappingFile:
    raw = yaml.safe_load(MAPPINGS_PATH.read_text(encoding="utf-8"))
    return CweMappingFile.model_validate(raw)


def in_scope_requirement_ids() -> set[str]:
    """Catalogue requirement ids that the mapping is expected to cover."""
    doc = load_mappings()
    annexes = set(doc.scope.annexes)
    return {
        r.id
        for catalogue in load_all()
        for r in catalogue.requirements
        if r.annex.value in annexes
    }


def check(doc: CweMappingFile | None = None) -> list[str]:
    """Return a list of problems; empty means the mapping file is sound.

    Kept as a function returning strings (rather than raising) so the CLI can print every
    problem at once instead of stopping at the first.
    """
    doc = doc if doc is not None else load_mappings()
    names = load_reference()
    problems: list[str] = []

    # 1. requirement ids resolve against the catalogue
    catalogue_ids = {r.id for c in load_all() for r in c.requirements}
    for entry in [*doc.mappings, *doc.unmapped]:
        if entry.requirement_id not in catalogue_ids:
            problems.append(f"{entry.requirement_id}: not a catalogue requirement")

    # 2. CWE names agree with the pinned MITRE reference
    for m in doc.mappings:
        expected = names.get(m.cwe)
        if expected is None:
            problems.append(f"{m.requirement_id} -> {m.cwe}: not in cwe-reference.json")
        elif expected != m.cwe_name:
            problems.append(
                f"{m.requirement_id} -> {m.cwe}: name {m.cwe_name!r} disagrees with "
                f"MITRE {expected!r}"
            )

    # 3. exhaustive coverage within scope
    covered = {m.requirement_id for m in doc.mappings} | {u.requirement_id for u in doc.unmapped}
    uncovered = in_scope_requirement_ids() - covered
    if uncovered:
        problems.append(
            "in-scope requirements neither mapped nor marked unmapped: "
            + ", ".join(sorted(uncovered))
        )

    return problems
