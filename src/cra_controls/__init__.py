"""cra-controls -- Annex I of the Cyber Resilience Act as a machine-readable catalogue.

This package supports preparation for compliance with Regulation (EU) 2024/2847. It is not
legal advice and does not constitute a conformity assessment. See DISCLAIMER.md.
"""

from cra_controls.models import (
    ID_PATTERN,
    Annex,
    Catalogue,
    Citation,
    Interpretation,
    Part,
    Requirement,
    RequirementType,
    Status,
    Translation,
    Verifiability,
    expected_id,
)

__all__ = [
    "ID_PATTERN",
    "Annex",
    "Catalogue",
    "Citation",
    "Interpretation",
    "Part",
    "Requirement",
    "RequirementType",
    "Status",
    "Translation",
    "Verifiability",
    "expected_id",
]

#: Catalogue version. Changing the text of any citation is a MAJOR bump. See CHANGELOG.md.
__version__ = "0.0.0"
