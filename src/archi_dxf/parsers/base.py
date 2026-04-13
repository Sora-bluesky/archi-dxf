"""Base class for manufacturer CADDS parsers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ezdxf.document import Drawing
    from ezdxf.entities import DXFGraphic


class CADDSParser(ABC):
    """Abstract base for manufacturer-specific CADDS format parsers."""

    @abstractmethod
    def geometry_layers(self) -> set[str]:
        """Return the set of layer names that contain geometry (not annotations)."""

    @abstractmethod
    def annotation_layers(self) -> set[str]:
        """Return the set of layer names that contain annotations/text."""

    def filter_geometry(self, doc: Drawing) -> list[DXFGraphic]:
        """Return only geometry-layer entities from the document."""
        geo_layers = self.geometry_layers()
        msp = doc.modelspace()
        return [e for e in msp if e.dxf.layer in geo_layers]

    def filter_annotations(self, doc: Drawing) -> list[DXFGraphic]:
        """Return only annotation-layer entities from the document."""
        ann_layers = self.annotation_layers()
        msp = doc.modelspace()
        return [e for e in msp if e.dxf.layer in ann_layers]
