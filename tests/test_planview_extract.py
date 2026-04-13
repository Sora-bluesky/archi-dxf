"""Tests for planview_extract module."""

import ezdxf
import pytest
from pathlib import Path

from archi_dxf.view_detect import detect_views
from archi_dxf.planview_extract import identify_planview, extract_to_dxf


def _make_line(msp, x1, y1, x2, y2, layer="0"):
    msp.add_line((x1, y1), (x2, y2), dxfattribs={"layer": layer})


class TestIdentifyPlanview:
    def test_selects_landscape_view(self):
        """Selects the landscape (wide) view as planview."""
        doc = ezdxf.new()
        msp = doc.modelspace()

        # Portrait view: 50x200
        for i in range(30):
            _make_line(msp, 0, i * 6, 50, i * 6 + 5)

        # Landscape view: 400x100 (offset far from portrait)
        for i in range(30):
            _make_line(msp, i * 13, 500, i * 13 + 12, 600)

        views = detect_views(msp, gap_threshold=50, min_entities=5)
        pv = identify_planview(views, min_aspect_ratio=2.0)
        assert pv is not None
        assert pv.aspect_ratio >= 2.0

    def test_no_planview_in_all_portrait(self):
        """Returns None when all views are portrait."""
        doc = ezdxf.new()
        msp = doc.modelspace()

        # Two portrait views
        for i in range(20):
            _make_line(msp, 0, i * 6, 50, i * 6 + 5)
        for i in range(20):
            _make_line(msp, 200, i * 6, 250, i * 6 + 5)

        views = detect_views(msp, gap_threshold=50, min_entities=5)
        pv = identify_planview(views, min_aspect_ratio=2.0)
        assert pv is None

    def test_prefers_most_detailed(self):
        """Among landscape candidates, picks the one with most entities."""
        doc = ezdxf.new()
        msp = doc.modelspace()

        # Landscape A: 20 entities
        for i in range(20):
            _make_line(msp, i * 20, 0, i * 20 + 15, 50)

        # Landscape B: 40 entities (offset in Y)
        for i in range(40):
            _make_line(msp, i * 10, 500, i * 10 + 8, 550)

        views = detect_views(msp, gap_threshold=100, min_entities=5)
        pv = identify_planview(views, min_aspect_ratio=2.0)
        assert pv is not None
        assert pv.entity_count == 40


class TestExtractToDxf:
    def test_creates_dxf_file(self, tmp_path):
        """extract_to_dxf creates a valid DXF file."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        for i in range(20):
            _make_line(msp, i * 10, 0, i * 10 + 8, 4)

        views = detect_views(msp, gap_threshold=50, min_entities=5)
        assert len(views) == 1

        output = tmp_path / "test_output.dxf"
        result = extract_to_dxf(views[0], output_path=output)
        assert result.exists()
        assert result.stat().st_size > 0

        # Verify the output DXF is loadable
        out_doc = ezdxf.readfile(str(result))
        out_msp = out_doc.modelspace()
        assert len(list(out_msp)) == 20

    def test_normalize_origin(self, tmp_path):
        """Entities are centered at origin when normalize_origin=True."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        # Lines at X=1000-1100
        for i in range(10):
            _make_line(msp, 1000 + i * 10, 500, 1000 + i * 10 + 8, 504)

        views = detect_views(msp, gap_threshold=50, min_entities=5)
        output = tmp_path / "normalized.dxf"
        extract_to_dxf(views[0], output_path=output, normalize_origin=True)

        out_doc = ezdxf.readfile(str(output))
        from ezdxf import bbox
        ext = bbox.extents(list(out_doc.modelspace()))
        # Center should be near origin
        assert abs(ext.center.x) < 1.0
        assert abs(ext.center.y) < 1.0

    def test_layer_assignment(self, tmp_path):
        """All entities get assigned to the specified layer."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        doc.layers.new("original")
        for i in range(10):
            _make_line(msp, i * 10, 0, i * 10 + 8, 4, layer="original")

        views = detect_views(msp, gap_threshold=50, min_entities=5)
        output = tmp_path / "relayered.dxf"
        extract_to_dxf(views[0], output_path=output, layer_name="sash")

        out_doc = ezdxf.readfile(str(output))
        for entity in out_doc.modelspace():
            assert entity.dxf.layer == "sash"

    def test_insunits_header(self, tmp_path):
        """Output DXF has correct INSUNITS header."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        for i in range(10):
            _make_line(msp, i * 10, 0, i * 10 + 8, 4)

        views = detect_views(msp, gap_threshold=50, min_entities=5)
        output = tmp_path / "insunits.dxf"
        extract_to_dxf(views[0], output_path=output, insunits=4)

        out_doc = ezdxf.readfile(str(output))
        assert out_doc.header["$INSUNITS"] == 4
