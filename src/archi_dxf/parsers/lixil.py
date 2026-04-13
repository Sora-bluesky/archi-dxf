"""LIXIL CADDS format parser.

LIXIL distributes CAD data in two layer-naming conventions:

    - **Detail format** (断面詳細図): LIX_HONTAI, LIX_KATAZAI, LIX_OBJECT,
      LIX_OSAMARI, LIX_POINT, LIX_SCALE
    - **Standard format** (姿図/CADDS): LIX_SHAPE, LIX_MOJI, LIX_POINT,
      LIX_SYMBOL, LIX_WAKU

Both formats use the ``LIX_`` prefix convention.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from archi_dxf.parsers.base import CADDSParser

if TYPE_CHECKING:
    from ezdxf.document import Drawing
    from ezdxf.entities import DXFGraphic


# ── Layer definitions ──────────────────────────────────────────────

DETAIL_GEOMETRY_LAYERS = {
    "LIX_HONTAI",
    "LIX_KATAZAI",
    "LIX_OBJECT",
    "LIX_OSAMARI",
}

DETAIL_ANNOTATION_LAYERS = {
    "LIX_MOJI",
    "LIX_POINT",
    "LIX_SCALE",
}

STANDARD_GEOMETRY_LAYERS = {
    "LIX_SHAPE",
}

STANDARD_ANNOTATION_LAYERS = {
    "LIX_MOJI",
    "LIX_POINT",
    "LIX_SYMBOL",
    "LIX_WAKU",
}

# Union of all known geometry layers
ALL_GEOMETRY_LAYERS = DETAIL_GEOMETRY_LAYERS | STANDARD_GEOMETRY_LAYERS

# Union of all known annotation layers
ALL_ANNOTATION_LAYERS = DETAIL_ANNOTATION_LAYERS | STANDARD_ANNOTATION_LAYERS


# ── Format detection ───────────────────────────────────────────────

def detect_cadds_format(doc: Drawing) -> str:
    """Detect which LIXIL CADDS layer convention is used.

    Detection is based on where entities actually reside, not just which
    layers are defined in the layer table (some DXFs define unused layers).

    Returns:
        ``"detail"`` for 断面詳細図 format,
        ``"standard"`` for 姿図/CADDS format,
        ``"unknown"`` if neither matches.
    """
    # Count entities on each layer group
    detail_count = 0
    standard_count = 0

    for entity in doc.modelspace():
        layer = entity.dxf.layer
        if layer in DETAIL_GEOMETRY_LAYERS:
            detail_count += 1
        elif layer in STANDARD_GEOMETRY_LAYERS:
            standard_count += 1

    if detail_count > 0 and standard_count == 0:
        return "detail"
    elif standard_count > 0 and detail_count == 0:
        return "standard"
    elif detail_count > 0 and standard_count > 0:
        # Both present — use whichever has more entities
        return "detail" if detail_count >= standard_count else "standard"
    else:
        return "unknown"


# ── Filtering ──────────────────────────────────────────────────────

def filter_geometry(doc: Drawing) -> list[DXFGraphic]:
    """Return only geometry-layer entities from a LIXIL CADDS DXF.

    Automatically detects the layer convention and filters accordingly.
    Falls back to all modelspace entities if no known layers are found.
    """
    fmt = detect_cadds_format(doc)
    msp = doc.modelspace()

    if fmt == "detail":
        geo_layers = DETAIL_GEOMETRY_LAYERS
    elif fmt == "standard":
        geo_layers = STANDARD_GEOMETRY_LAYERS
    else:
        # Unknown format — return all non-text entities
        return [
            e
            for e in msp
            if e.dxftype() not in ("TEXT", "MTEXT", "DIMENSION")
        ]

    return [e for e in msp if e.dxf.layer in geo_layers]


def filter_annotations(doc: Drawing) -> list[DXFGraphic]:
    """Return only annotation-layer entities from a LIXIL CADDS DXF."""
    fmt = detect_cadds_format(doc)
    msp = doc.modelspace()

    if fmt == "detail":
        ann_layers = DETAIL_ANNOTATION_LAYERS
    elif fmt == "standard":
        ann_layers = STANDARD_ANNOTATION_LAYERS
    else:
        return [
            e for e in msp if e.dxftype() in ("TEXT", "MTEXT", "DIMENSION")
        ]

    return [e for e in msp if e.dxf.layer in ann_layers]


# ── OOP interface ──────────────────────────────────────────────────

class LixilParser(CADDSParser):
    """LIXIL CADDS parser implementing the CADDSParser interface."""

    def __init__(self, doc: Drawing) -> None:
        self._format = detect_cadds_format(doc)

    def geometry_layers(self) -> set[str]:
        if self._format == "detail":
            return DETAIL_GEOMETRY_LAYERS
        elif self._format == "standard":
            return STANDARD_GEOMETRY_LAYERS
        return set()

    def annotation_layers(self) -> set[str]:
        if self._format == "detail":
            return DETAIL_ANNOTATION_LAYERS
        elif self._format == "standard":
            return STANDARD_ANNOTATION_LAYERS
        return set()
