"""Identify and extract plan views from detected view regions."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import ezdxf
from ezdxf.entities import DXFGraphic

from archi_dxf.view_detect import ViewRegion


def identify_planview(
    views: list[ViewRegion],
    *,
    min_aspect_ratio: float = 2.0,
    min_entities: int = 20,
) -> Optional[ViewRegion]:
    """Identify the plan view (horizontal cross-section) among detected views.

    Plan views are typically wider than tall (landscape) and contain
    a high density of LINE/ARC entities (frame profiles).

    Selection criteria (in priority order):
        1. Aspect ratio >= min_aspect_ratio (landscape)
        2. At least min_entities entities
        3. Highest entity count among candidates (most detailed view)

    Args:
        views: Detected view regions from detect_views().
        min_aspect_ratio: Minimum width/height ratio for plan view candidates.
        min_entities: Minimum entity count for candidates.

    Returns:
        The most likely plan view region, or None if no candidates found.
    """
    candidates = [
        v
        for v in views
        if v.aspect_ratio >= min_aspect_ratio and v.entity_count >= min_entities
    ]

    if not candidates:
        return None

    # Prefer the candidate with the most entities (most detailed)
    return max(candidates, key=lambda v: v.entity_count)


def extract_to_dxf(
    view: ViewRegion,
    *,
    output_path: str | Path,
    normalize_origin: bool = True,
    layer_name: str = "window",
    insunits: int = 4,
) -> Path:
    """Write a ViewRegion to a standalone DXF file.

    Args:
        view: The view region to export.
        output_path: Path for the output DXF file.
        normalize_origin: If True, translate entities so bbox is centered at origin.
        layer_name: Target layer name for all entities.
        insunits: DXF INSUNITS value (4=mm, default).

    Returns:
        Path to the created DXF file.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    doc = ezdxf.new("R2010")
    doc.header["$INSUNITS"] = insunits
    msp = doc.modelspace()

    # Ensure target layer exists
    if layer_name not in doc.layers:
        doc.layers.new(name=layer_name)

    # Calculate translation offset for origin normalization
    dx, dy = 0.0, 0.0
    if normalize_origin and view.bbox.has_data:
        center = view.bbox.center
        dx = -center.x
        dy = -center.y

    # Flatten INSERT entities into primitives before copying
    flattened = _flatten_entities(view.entities)

    # Copy entities to new document
    for entity in flattened:
        copied = _copy_entity_to_msp(entity, msp, layer_name)
        if copied is not None and (dx != 0.0 or dy != 0.0):
            try:
                copied.translate(dx, dy, 0)
            except Exception:
                pass  # Some entity types may not support translate

    doc.saveas(str(output_path))
    return output_path


def _flatten_entities(entities: list[DXFGraphic]) -> list[DXFGraphic]:
    """Flatten INSERT entities into their constituent primitives.

    INSERT (block references) and POLYLINE entities are expanded so that
    the export copier only needs to handle simple geometry types.
    """
    result: list[DXFGraphic] = []
    for entity in entities:
        dxftype = entity.dxftype()
        if dxftype == "INSERT":
            # Expand block reference into virtual primitives
            try:
                for virtual in entity.virtual_entities():
                    result.append(virtual)
            except Exception:
                pass  # Skip if block cannot be resolved
        elif dxftype == "POLYLINE":
            # Convert 2D polyline vertices to LWPOLYLINE-style handling
            try:
                for virtual in entity.virtual_entities():
                    result.append(virtual)
            except (AttributeError, Exception):
                # Fallback: extract vertices as lines
                vertices = list(entity.vertices)
                for i in range(len(vertices) - 1):
                    result.append(entity)  # Keep original for line extraction
                    break
        else:
            result.append(entity)
    return result


def _copy_entity_to_msp(
    entity: DXFGraphic,
    msp: ezdxf.layouts.BaseLayout,
    layer_name: str,
) -> Optional[DXFGraphic]:
    """Copy a single entity into a new modelspace."""
    dxftype = entity.dxftype()

    if dxftype == "LINE":
        return msp.add_line(
            entity.dxf.start,
            entity.dxf.end,
            dxfattribs={"layer": layer_name},
        )
    elif dxftype == "ARC":
        return msp.add_arc(
            center=entity.dxf.center,
            radius=entity.dxf.radius,
            start_angle=entity.dxf.start_angle,
            end_angle=entity.dxf.end_angle,
            dxfattribs={"layer": layer_name},
        )
    elif dxftype == "CIRCLE":
        return msp.add_circle(
            center=entity.dxf.center,
            radius=entity.dxf.radius,
            dxfattribs={"layer": layer_name},
        )
    elif dxftype == "LWPOLYLINE":
        points = list(entity.get_points(format="xyseb"))
        new_ent = msp.add_lwpolyline(
            points,
            close=entity.closed,
            dxfattribs={"layer": layer_name},
        )
        if entity.dxf.hasattr("const_width"):
            new_ent.dxf.const_width = entity.dxf.const_width
        return new_ent
    elif dxftype == "SPLINE":
        try:
            control_points = list(entity.control_points)
            if control_points:
                return msp.add_spline(
                    control_points,
                    dxfattribs={"layer": layer_name},
                )
        except Exception:
            pass
        return None
    else:
        # Unsupported entity type — skip silently
        return None
