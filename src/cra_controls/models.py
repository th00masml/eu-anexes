"""Data model for the CRA control catalogue.

This module is the single source of truth for the shape of a requirement record.
``schema/requirement.schema.json`` is *generated* from these models; a test asserts that the
committed file is current, so the two can never drift apart.

Nothing here encodes the content of the Regulation. It encodes the shape of a record about
the Regulation, and the rules that make a record citable.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_validator,
)

# ---------------------------------------------------------------------------
# The identifier grammar. Frozen before the catalogue was populated.
# ---------------------------------------------------------------------------

#: Grammar: ``CRA-A{annex}-P{part}-{point}{subpoint}``
#:
#: ``annex``     Arabic numeral of the annex, 1-8 (the Regulation has Annexes I-VIII).
#: ``part``      Optional. Present only for annexes that are divided into parts.
#: ``point``     Two digits, zero padded, never ``00``.
#: ``subpoint``  Optional single lowercase letter.
#:
#: The source text prints its labels parenthesised -- ``(1)``, ``(a)`` -- not ``1.``.
#: The zero padding in the identifier is a deliberate normalisation, not a quotation;
#: see ``mappings/README.md``.
#:
#: Widening this pattern is a major version bump. A ninth annex introduced by an amending
#: act is a deliberate schema change, not something the pattern should silently absorb.
ID_PATTERN = r"^CRA-A[1-8](?:-P[12])?-(?:0[1-9]|[1-9][0-9])[a-z]?$"

#: Any field carrying this marker is explicitly unverified against the Official Journal.
VERIFY_MARKER = "[VERIFY"

ROMAN_TO_ARABIC = {
    "I": 1,
    "II": 2,
    "III": 3,
    "IV": 4,
    "V": 5,
    "VI": 6,
    "VII": 7,
    "VIII": 8,
}


class Annex(StrEnum):
    """Annexes of Regulation (EU) 2024/2847."""

    # E741 flags `I` as an ambiguous name. Here it is the Roman numeral the Act itself uses;
    # renaming it to please the linter would make `Annex.I` unreadable.
    I = "I"  # noqa: E741
    II = "II"
    III = "III"
    IV = "IV"
    V = "V"
    VI = "VI"
    VII = "VII"
    VIII = "VIII"


class Part(StrEnum):
    """Parts within an annex. Only Annex I is known to be divided into parts."""

    I = "I"  # noqa: E741 -- Roman numeral, see Annex above
    II = "II"


class RequirementType(StrEnum):
    PRODUCT_PROPERTY = "product-property"
    VULNERABILITY_HANDLING = "vulnerability-handling"
    USER_INFORMATION = "user-information"


class Verifiability(StrEnum):
    AUTOMATABLE = "automatable"
    MANUAL = "manual"
    DOCUMENTARY = "documentary"


class Status(StrEnum):
    #: Entered, but numbering and text are not confirmed against the Official Journal.
    DRAFT = "draft"
    #: Confirmed against the Official Journal text.
    VERIFIED = "verified"
    #: No longer part of the Regulation. Kept forever; identifiers are never reused.
    WITHDRAWN = "withdrawn"


NonEmptyStr = Annotated[str, StringConstraints(min_length=1, strip_whitespace=True)]
RequirementId = Annotated[str, StringConstraints(pattern=ID_PATTERN)]


def expected_id(
    annex: Annex,
    part: Part | None,
    point: str,
    subpoint: str | None,
) -> str:
    """Derive the canonical identifier from the structural fields.

    The identifier is redundant with ``annex``/``part``/``point``/``subpoint`` by design:
    it is the human-facing handle, and the redundancy lets us catch transcription errors,
    which are the most likely defect when entering a catalogue by hand.
    """
    out = f"CRA-A{ROMAN_TO_ARABIC[annex.value]}"
    if part is not None:
        out += f"-P{ROMAN_TO_ARABIC[part.value]}"
    out += f"-{int(point):02d}"
    if subpoint:
        out += subpoint
    return out


class Citation(BaseModel):
    """The quoted source text. A record without this is not a catalogue entry."""

    model_config = ConfigDict(extra="forbid")

    en: NonEmptyStr = Field(
        description="Verbatim text of the requirement, quoted from the English language version."
    )
    source_url: AnyHttpUrl = Field(
        description="URL of the source the text was quoted from."
    )
    retrieved: date = Field(
        description="Date the text was retrieved from source_url."
    )


class Translation(BaseModel):
    """Language versions other than English.

    ``pl`` must be taken from the official Polish language version on EUR-Lex. Machine
    translation of the English text is not acceptable and must never be recorded here.
    """

    model_config = ConfigDict(extra="forbid")

    pl: NonEmptyStr | None = None


class Interpretation(BaseModel):
    """Where the authorial decisions are recorded.

    Splitting a legal text into atoms is a judgement call; two competent people would split
    differently. ``split_rationale`` is required so a reader can reconstruct the reasoning
    rather than guess at it.
    """

    model_config = ConfigDict(extra="forbid")

    split_rationale: NonEmptyStr = Field(
        description="Why this record covers exactly this much of the source text."
    )
    open_questions: list[str] = Field(
        default_factory=list,
        description="Ambiguities left unresolved, ideally carrying a [VERIFY] marker.",
    )


class Requirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: RequirementId
    annex: Annex
    part: Part | None = None
    point: Annotated[str, StringConstraints(pattern=r"^[1-9][0-9]?$")] = Field(
        description="Point number as printed in the source, without parentheses."
    )
    subpoint: Annotated[str, StringConstraints(pattern=r"^[a-z]$")] | None = None

    type: RequirementType
    verifiability: Verifiability
    status: Status = Status.DRAFT

    citation: Citation
    translation: Translation = Field(default_factory=Translation)
    interpretation: Interpretation

    supersedes: RequirementId | None = None
    superseded_by: RequirementId | None = None

    @model_validator(mode="after")
    def _id_agrees_with_structure(self) -> Requirement:
        want = expected_id(self.annex, self.part, self.point, self.subpoint)
        if self.id != want:
            raise ValueError(
                f"identifier {self.id!r} does not match its structural fields; "
                f"annex={self.annex.value} part={self.part.value if self.part else None} "
                f"point={self.point} subpoint={self.subpoint} implies {want!r}"
            )
        return self

    @model_validator(mode="after")
    def _verified_records_are_complete(self) -> Requirement:
        if self.status is not Status.VERIFIED:
            return self
        if VERIFY_MARKER in self.citation.en:
            raise ValueError(
                f"{self.id}: status is 'verified' but the citation still carries a "
                f"{VERIFY_MARKER}...] marker"
            )
        if self.translation.pl is None:
            raise ValueError(
                f"{self.id}: status is 'verified' but there is no Polish text; the PL "
                "version must be taken from the official language version, not translated"
            )
        return self


class Catalogue(BaseModel):
    """One annex worth of requirements."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = Field(default=1, ge=1, le=1)
    annex: Annex
    requirements: list[Requirement] = Field(default_factory=list)

    @model_validator(mode="after")
    def _identifiers_are_unique(self) -> Catalogue:
        seen: set[str] = set()
        for req in self.requirements:
            if req.id in seen:
                raise ValueError(f"duplicate identifier {req.id!r}")
            seen.add(req.id)
        return self

    @model_validator(mode="after")
    def _requirements_belong_to_this_annex(self) -> Catalogue:
        for req in self.requirements:
            if req.annex is not self.annex:
                raise ValueError(
                    f"{req.id}: record is in the Annex {self.annex.value} file but declares "
                    f"annex {req.annex.value}"
                )
        return self
