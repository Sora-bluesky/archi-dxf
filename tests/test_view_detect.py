"""Tests for view_detect module."""

import ezdxf
import pytest

from archi_dxf.view_detect import ViewRegion, detect_views


def _make_line(msp, x1, y1, x2, y2, layer="0"):
    """Helper to add a line to modelspace."""
    msp.add_line((x1, y1), (x2, y2), dxfattribs={"layer": layer})


class TestViewRegion:
    def test_aspect_ratio_landscape(self):
        """Landscape views have aspect_ratio > 1."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        # Dense cluster of lines forming a landscape shape
        for i in range(10):
            _make_line(msp, i * 20, 0, i * 20 + 15, 50)

        views = detect_views(msp, gap_threshold=50, min_entities=1)
        assert len(views) == 1
        assert views[0].aspect_ratio > 1.0

    def test_aspect_ratio_portrait(self):
        """Portrait views have aspect_ratio < 1."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        # Dense cluster of lines forming a portrait shape
        for i in range(10):
            _make_line(msp, 0, i * 20, 50, i * 20 + 15)

        views = detect_views(msp, gap_threshold=50, min_entities=1)
        assert len(views) == 1
        assert views[0].aspect_ratio < 1.0


class TestDetectViews:
    def test_single_cluster(self):
        """All entities close together form a single view."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        for i in range(10):
            _make_line(msp, i * 5, 0, i * 5 + 4, 4)

        views = detect_views(msp, gap_threshold=10)
        assert len(views) == 1
        assert views[0].entity_count == 10

    def test_two_views_y_gap(self):
        """Entities separated by Y gap form two views."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        # Group 1: Y near 0
        for i in range(10):
            _make_line(msp, i * 5, 0, i * 5 + 4, 4)
        # Group 2: Y near 200
        for i in range(10):
            _make_line(msp, i * 5, 200, i * 5 + 4, 204)

        views = detect_views(msp, gap_threshold=50)
        assert len(views) == 2

    def test_two_views_x_gap(self):
        """Entities separated by X gap form two views."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        # Group 1: X near 0
        for i in range(10):
            _make_line(msp, 0, i * 5, 4, i * 5 + 4)
        # Group 2: X near 500
        for i in range(10):
            _make_line(msp, 500, i * 5, 504, i * 5 + 4)

        views = detect_views(msp, gap_threshold=50)
        assert len(views) == 2

    def test_grid_layout(self):
        """2x2 grid of entity clusters produces 4 views."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        offsets = [(0, 0), (200, 0), (0, 200), (200, 200)]
        for ox, oy in offsets:
            for i in range(6):
                _make_line(msp, ox + i * 5, oy, ox + i * 5 + 4, oy + 4)

        views = detect_views(msp, gap_threshold=50)
        assert len(views) == 4

    def test_min_entities_filter(self):
        """Views with fewer than min_entities are discarded."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        # Group 1: 10 entities
        for i in range(10):
            _make_line(msp, i * 5, 0, i * 5 + 4, 4)
        # Group 2: only 2 entities
        _make_line(msp, 500, 0, 504, 4)
        _make_line(msp, 505, 0, 509, 4)

        views = detect_views(msp, gap_threshold=50, min_entities=5)
        assert len(views) == 1

    def test_empty_input(self):
        """Empty entity list returns no views."""
        assert detect_views([]) == []

    def test_layer_stats(self):
        """ViewRegion correctly tracks layer statistics."""
        doc = ezdxf.new()
        msp = doc.modelspace()
        doc.layers.new("A")
        doc.layers.new("B")
        for i in range(5):
            _make_line(msp, i * 5, 0, i * 5 + 4, 4, layer="A")
        for i in range(3):
            _make_line(msp, i * 5, 5, i * 5 + 4, 9, layer="B")

        views = detect_views(msp, gap_threshold=100, min_entities=1)
        assert len(views) == 1
        assert views[0].layer_stats["A"] == 5
        assert views[0].layer_stats["B"] == 3

    def test_real_cadds_standard(self, fix_cadds_dxf):
        """Standard CADDS format produces multiple views."""
        from archi_dxf.parsers.lixil import filter_geometry

        doc = ezdxf.readfile(str(fix_cadds_dxf))
        geo = filter_geometry(doc)
        views = detect_views(geo, gap_threshold=1200)
        assert len(views) > 10  # CADDS grid has many views

    def test_real_cadds_detail(self, detail_cadds_dxf):
        """Detail CADDS format produces a few views."""
        from archi_dxf.parsers.lixil import filter_geometry

        doc = ezdxf.readfile(str(detail_cadds_dxf))
        geo = filter_geometry(doc)
        views = detect_views(geo, gap_threshold=20)
        assert 2 <= len(views) <= 10
