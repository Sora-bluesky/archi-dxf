"""Shared test fixtures for archi-dxf."""

from __future__ import annotations

from pathlib import Path

import pytest

# draftml project root (sibling directory)
DRAFTML_ROOT = Path(__file__).resolve().parent.parent.parent / "draftml"
CAD_LIBRARY = DRAFTML_ROOT / ".reference" / "cad-library" / "lixil"
LIXIL_DOWNLOADS = DRAFTML_ROOT / "output" / "lixil_downloads"


def _skip_if_missing(path: Path) -> Path:
    if not path.exists():
        pytest.skip(f"Test data not found: {path}")
    return path


@pytest.fixture
def planview_dxf() -> Path:
    return _skip_if_missing(CAD_LIBRARY / "lixil_ew_planview.dxf")


@pytest.fixture
def fix_cadds_dxf() -> Path:
    return _skip_if_missing(LIXIL_DOWNLOADS / "EW_FIX_LSMKE040.dxf")


@pytest.fixture
def detail_cadds_dxf() -> Path:
    return _skip_if_missing(CAD_LIBRARY / "D614G10187_CADDS.dxf")
