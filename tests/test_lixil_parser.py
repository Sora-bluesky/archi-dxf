"""Tests for parsers/lixil module."""

import ezdxf
import pytest

from archi_dxf.parsers.lixil import (
    detect_cadds_format,
    filter_annotations,
    filter_geometry,
    LixilParser,
    DETAIL_GEOMETRY_LAYERS,
    STANDARD_GEOMETRY_LAYERS,
)


class TestDetectCaddsFormat:
    def test_detail_format(self):
        """Detect detail format when LIX_HONTAI entities exist."""
        doc = ezdxf.new()
        doc.layers.new("LIX_HONTAI")
        msp = doc.modelspace()
        msp.add_line((0, 0), (10, 10), dxfattribs={"layer": "LIX_HONTAI"})

        assert detect_cadds_format(doc) == "detail"

    def test_standard_format(self):
        """Detect standard format when LIX_SHAPE entities exist."""
        doc = ezdxf.new()
        doc.layers.new("LIX_SHAPE")
        msp = doc.modelspace()
        msp.add_line((0, 0), (10, 10), dxfattribs={"layer": "LIX_SHAPE"})

        assert detect_cadds_format(doc) == "standard"

    def test_unknown_format(self):
        """Return unknown when no LIXIL layers have entities."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        msp.add_line((0, 0), (10, 10))  # layer "0"

        assert detect_cadds_format(doc) == "unknown"

    def test_both_formats_prefers_majority(self):
        """When both formats present, prefer the one with more entities."""
        doc = ezdxf.new()
        doc.layers.new("LIX_HONTAI")
        doc.layers.new("LIX_SHAPE")
        msp = doc.modelspace()
        # 1 detail entity
        msp.add_line((0, 0), (10, 10), dxfattribs={"layer": "LIX_HONTAI"})
        # 3 standard entities
        for i in range(3):
            msp.add_line((0, i), (10, i), dxfattribs={"layer": "LIX_SHAPE"})

        assert detect_cadds_format(doc) == "standard"

    def test_real_standard(self, fix_cadds_dxf):
        """Real standard CADDS file is detected correctly."""
        doc = ezdxf.readfile(str(fix_cadds_dxf))
        assert detect_cadds_format(doc) == "standard"

    def test_real_detail(self, detail_cadds_dxf):
        """Real detail CADDS file is detected correctly."""
        doc = ezdxf.readfile(str(detail_cadds_dxf))
        assert detect_cadds_format(doc) == "detail"


class TestFilterGeometry:
    def test_filters_annotation_layers(self):
        """Geometry filter excludes annotation layers."""
        doc = ezdxf.new()
        doc.layers.new("LIX_SHAPE")
        doc.layers.new("LIX_MOJI")
        msp = doc.modelspace()
        msp.add_line((0, 0), (10, 10), dxfattribs={"layer": "LIX_SHAPE"})
        msp.add_line((0, 0), (10, 10), dxfattribs={"layer": "LIX_MOJI"})

        geo = filter_geometry(doc)
        assert len(geo) == 1
        assert geo[0].dxf.layer == "LIX_SHAPE"

    def test_unknown_format_excludes_text(self):
        """Unknown format falls back to excluding TEXT/MTEXT."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        msp.add_line((0, 0), (10, 10))
        msp.add_text("hello", dxfattribs={"insert": (0, 0)})

        geo = filter_geometry(doc)
        assert len(geo) == 1

    def test_real_standard_has_entities(self, fix_cadds_dxf):
        """Real standard CADDS file returns geometry entities."""
        doc = ezdxf.readfile(str(fix_cadds_dxf))
        geo = filter_geometry(doc)
        assert len(geo) > 1000


class TestFilterAnnotations:
    def test_returns_annotation_layers(self):
        """Annotation filter returns only annotation layers."""
        doc = ezdxf.new()
        doc.layers.new("LIX_SHAPE")
        doc.layers.new("LIX_MOJI")
        msp = doc.modelspace()
        msp.add_line((0, 0), (10, 10), dxfattribs={"layer": "LIX_SHAPE"})
        msp.add_line((0, 0), (10, 10), dxfattribs={"layer": "LIX_MOJI"})

        ann = filter_annotations(doc)
        assert len(ann) == 1
        assert ann[0].dxf.layer == "LIX_MOJI"


class TestLixilParser:
    def test_parser_interface(self):
        """LixilParser implements CADDSParser interface."""
        doc = ezdxf.new()
        doc.layers.new("LIX_SHAPE")
        msp = doc.modelspace()
        msp.add_line((0, 0), (10, 10), dxfattribs={"layer": "LIX_SHAPE"})

        parser = LixilParser(doc)
        assert "LIX_SHAPE" in parser.geometry_layers()
        geo = parser.filter_geometry(doc)
        assert len(geo) == 1
