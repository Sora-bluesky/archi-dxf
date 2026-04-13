"""Detect individual view regions in multi-view DXF files.

Uses gap-based spatial segmentation (not DBSCAN) for reliable detection
of view regions in manufacturer CADDS drawings.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Optional

from ezdxf import bbox as ezdxf_bbox
from ezdxf.entities import DXFGraphic
from ezdxf.math import BoundingBox, Vec3


@dataclass
class ViewRegion:
    """A detected view region within a multi-view DXF."""

    entities: list[DXFGraphic] = field(repr=False)
    bbox: BoundingBox = field(repr=False)
    layer_stats: dict[str, int] = field(default_factory=dict)
    type_stats: dict[str, int] = field(default_factory=dict)

    @property
    def width(self) -> float:
        return self.bbox.size.x if self.bbox.has_data else 0.0

    @property
    def height(self) -> float:
        return self.bbox.size.y if self.bbox.has_data else 0.0

    @property
    def aspect_ratio(self) -> float:
        """Width / height. >1 means landscape, <1 means portrait."""
        h = self.height
        if h < 1e-6:
            return float("inf")
        return self.width / h

    @property
    def entity_count(self) -> int:
        return len(self.entities)

    @property
    def center(self) -> Vec3:
        return self.bbox.center if self.bbox.has_data else Vec3(0, 0, 0)


@dataclass
class _EntityInfo:
    """Cached bbox info for an entity."""

    index: int
    bbox: BoundingBox
    center: Vec3


def _compute_entity_bbox(entity: DXFGraphic) -> Optional[BoundingBox]:
    """Compute bounding box for a single entity."""
    bb = ezdxf_bbox.extents([entity])
    return bb if bb.has_data else None


def _split_by_edge_gaps(
    infos: list[_EntityInfo],
    gap_threshold: float,
    axis: str,
) -> list[list[int]]:
    """Split entities into groups by gaps between bbox edges.

    Measures the gap from the max edge of the previous group to the
    min edge of the next entity (not center-to-center distance).

    Args:
        infos: Entity info objects to split.
        axis: "x" or "y" — which axis to measure gaps on.

    Returns:
        List of groups, each group is a list of original indices.
    """
    if not infos:
        return []

    def _min_edge(info: _EntityInfo) -> float:
        return info.bbox.extmin.y if axis == "y" else info.bbox.extmin.x

    def _max_edge(info: _EntityInfo) -> float:
        return info.bbox.extmax.y if axis == "y" else info.bbox.extmax.x

    def _sort_key(info: _EntityInfo) -> float:
        return info.center.y if axis == "y" else info.center.x

    sorted_infos = sorted(infos, key=_sort_key)

    groups: list[list[int]] = [[sorted_infos[0].index]]
    group_max_edge = _max_edge(sorted_infos[0])

    for i in range(1, len(sorted_infos)):
        current_min = _min_edge(sorted_infos[i])
        gap = current_min - group_max_edge

        if gap > gap_threshold:
            groups.append([])
            group_max_edge = _max_edge(sorted_infos[i])
        else:
            group_max_edge = max(group_max_edge, _max_edge(sorted_infos[i]))

        groups[-1].append(sorted_infos[i].index)

    return groups


def detect_views(
    entities: Iterable[DXFGraphic],
    *,
    gap_threshold: float = 50.0,
    min_entities: int = 5,
    axis: str = "both",
) -> list[ViewRegion]:
    """Detect view regions in a multi-view DXF by spatial gap analysis.

    Algorithm:
        1. Compute bbox center for each entity
        2. Sort by Y coordinate, split into rows by Y-gaps
        3. Within each row, sort by X coordinate, split into columns by X-gaps
        4. Each resulting cell is a ViewRegion

    Args:
        entities: DXF entities to analyze.
        gap_threshold: Minimum gap (mm) between views to trigger a split.
        min_entities: Discard regions with fewer entities than this.
        axis: "y" for row-only, "x" for column-only, "both" for grid.

    Returns:
        List of ViewRegion objects sorted by position (top-left first).
    """
    # Step 1: collect entities with their bbox info
    ent_list: list[DXFGraphic] = list(entities)
    infos: list[_EntityInfo] = []

    for i, e in enumerate(ent_list):
        bb = _compute_entity_bbox(e)
        if bb is not None:
            infos.append(_EntityInfo(index=i, bbox=bb, center=bb.center))

    if not infos:
        return []

    # Step 2: split by Y coordinate edge gaps (rows)
    if axis in ("y", "both"):
        row_groups = _split_by_edge_gaps(infos, gap_threshold, axis="y")
    else:
        row_groups = [[info.index for info in infos]]

    # Build lookup from index to _EntityInfo
    info_by_idx = {info.index: info for info in infos}

    # Step 3: within each row, split by X coordinate edge gaps (columns)
    cells: list[list[int]] = []
    for row_indices in row_groups:
        if axis in ("x", "both"):
            row_infos = [info_by_idx[i] for i in row_indices]
            col_groups = _split_by_edge_gaps(row_infos, gap_threshold, axis="x")
            cells.extend(col_groups)
        else:
            cells.append(row_indices)

    # Step 4: build ViewRegion for each cell
    regions: list[ViewRegion] = []
    for cell_indices in cells:
        if len(cell_indices) < min_entities:
            continue

        cell_entities = [ent_list[i] for i in cell_indices]
        cell_bbox = ezdxf_bbox.extents(cell_entities)

        # Compute stats
        layer_stats: dict[str, int] = {}
        type_stats: dict[str, int] = {}
        for e in cell_entities:
            layer = e.dxf.layer
            layer_stats[layer] = layer_stats.get(layer, 0) + 1
            dtype = e.dxftype()
            type_stats[dtype] = type_stats.get(dtype, 0) + 1

        regions.append(
            ViewRegion(
                entities=cell_entities,
                bbox=cell_bbox,
                layer_stats=layer_stats,
                type_stats=type_stats,
            )
        )

    # Sort by position: top-to-bottom (descending Y), then left-to-right
    regions.sort(key=lambda r: (-r.center.y, r.center.x))
    return regions
