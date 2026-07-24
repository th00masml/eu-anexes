"""Locating the catalogue files at runtime.

The catalogue is shipped inside the wheel (see `force-include` in pyproject.toml) so that
`pipx run cra-controls list` works without a checkout. When running from a source tree the
packaged copy is absent, so the repository copy is used instead.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from cra_controls.models import Catalogue

_PACKAGED = Path(__file__).resolve().parent / "catalogue"
_REPO = Path(__file__).resolve().parents[2] / "catalogue"


def catalogue_dir() -> Path:
    for candidate in (_PACKAGED, _REPO):
        if candidate.is_dir() and any(candidate.glob("annex-*.yaml")):
            return candidate
    raise FileNotFoundError(
        "no catalogue directory found; looked in "
        f"{_PACKAGED} and {_REPO}"
    )


def catalogue_files() -> list[Path]:
    return sorted(catalogue_dir().glob("annex-*.yaml"))


def load_all() -> list[Catalogue]:
    out = []
    for path in catalogue_files():
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        out.append(Catalogue.model_validate(raw if raw is not None else {}))
    return out
