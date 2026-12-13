"""Path-level construction and vector print-scale checks; physical fit is untested."""
from __future__ import annotations

from copy import deepcopy
import importlib
import importlib.util
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

import pytest
from shapely import affinity
from shapely.geometry import LineString, Point, box
import yaml


ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
MODULE_SPEC = importlib.util.spec_from_file_location(
    "chelsea_pattern", TOOLS / "chelsea_pattern.py"
)
mod = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(mod)
SVG_NS = {"s": "http://www.w3.org/2000/svg"}


@pytest.fixture
def spec():
    return yaml.safe_load((ROOT / "specs/dolls/chelsea.yaml").read_text())


@pytest.fixture
def pattern(spec):
    return mod.draft(spec)


@pytest.fixture
def parts(pattern):
    return {piece["key"]: piece for piece in pattern["pieces"]}


def line_length(points):
    return LineString(points).length


def width_at(shape, y):
    return shape.intersection(LineString([(-1000, y), (1000, y)])).length


def svg_points(element):
    return [tuple(map(float, pair.split(",")))
            for pair in element.attrib["points"].split()]


def test_five_cut_pieces_include_two_mirrored_backs(parts):
    assert set(parts) == set("ABCDE")
    for piece in parts.values():
        assert piece["finished"].is_valid and piece["finished"].area > 0
        assert piece["cut"].is_valid and piece["cut"].area > 0
        assert piece["cut"].buffer(1e-8).covers(piece["finished"])
    for left, right in [("B", "C"), ("D", "E")]:
        for shape in ["finished", "cut"]:
            reflected = affinity.scale(parts[left][shape], -1, 1, origin=(0, 0))
            assert reflected.equals(parts[right][shape])


def test_sewing_paths_match_and_notches_meet(parts, spec):
    front = parts["A"]
    for side, back_key, sleeve_key, suffix in [
        ("right", "B", "D", "R"), ("left", "C", "E", "L")
    ]:
        back, sleeve = parts[back_key], parts[sleeve_key]
        for seam in ["shoulder", "side"]:
            assert line_length(front["seams"][f"{seam}_{side}"]) == pytest.approx(
                line_length(back["seams"][seam]), abs=1e-9
            )
        front_arm = front["seams"][f"armhole_{side}"]
        back_arm = back["seams"]["armhole"]
        attachment = sleeve["seams"]["attachment"]
        assert line_length(attachment) == pytest.approx(
            line_length(front_arm) + line_length(back_arm), abs=1e-9
        )
        assert math.dist(attachment[0], sleeve["marks"]["S"]) == pytest.approx(
            line_length(front_arm), abs=1e-9
        )
        assert math.dist(sleeve["marks"]["S"], attachment[-1]) == pytest.approx(
            line_length(back_arm), abs=1e-9
        )
        assert front["marks"][f"S{suffix}"] == front_arm[0]
        assert front["marks"][f"U{suffix}"] == front_arm[-1]
        assert back["marks"]["S"] == back_arm[0]
        assert back["marks"]["U"] == back_arm[-1]
        assert front_arm[-1] == front["seams"][f"side_{side}"][0]
        assert back_arm[-1] == back["seams"]["side"][0]
        for sleeve_side in ["side_left", "side_right"]:
            assert line_length(sleeve["seams"][sleeve_side]) == pytest.approx(
                spec["body"]["sleeve_inseam"], abs=1e-9
            )


def test_finished_girths_remove_overlap_and_sleeves_clear_hand(parts, spec):
    armhole_y = parts["A"]["seams"]["armhole_right"][-1][1]
    hem_y = parts["A"]["folds"]["hem"][0][1]
    overlap = abs(parts["B"]["folds"]["back"][0][0]
                  - parts["C"]["folds"]["back"][0][0])
    assert overlap == pytest.approx(6)
    for y, expected in [(armhole_y, 75), (hem_y, 79)]:
        circumference = sum(width_at(parts[key]["finished"], y)
                            for key in "ABC") - overlap
        assert circumference == pytest.approx(expected, abs=1e-9)
    required_clearance = spec["body"]["sleeve_clearance"] + spec["design"]["sleeve_ease"]
    for key in "DE":
        sleeve = parts[key]
        assert line_length(sleeve["folds"]["cuff"]) == pytest.approx(34)
        assert line_length(sleeve["folds"]["cuff"]) >= required_clearance
        for fraction in [0, .25, .75, 1]:
            y = fraction * spec["body"]["sleeve_inseam"]
            assert width_at(sleeve["finished"], y) >= required_clearance - 1e-9


def test_back_opening_has_separate_overlap_and_turnunder(parts, spec):
    for key, sign in [("B", -1), ("C", 1)]:
        back = parts[key]
        assert {x for x, _ in back["centre"]} == {0}
        assert {x for x, _ in back["folds"]["back"]} == {sign * 3}
        raw_x = back["cut"].bounds[0 if sign < 0 else 2]
        assert raw_x == pytest.approx(sign * 8)
        assert abs(raw_x - back["folds"]["back"][0][0]) == pytest.approx(5)
        assert "back" not in back["seams"]  # The opening must not be sewn shut.
        assert back["folds"]["back"][-1][1] == spec["design"]["body_length"]
        neck_start, true_centre = back["folds"]["neck"][:2]
        assert neck_start == (sign * 3, spec["design"]["back_neck_depth"])
        assert true_centre == (0, spec["design"]["back_neck_depth"])


def test_cut_allowances_are_measured_from_finished_edges(parts, spec):
    front, back, sleeve = parts["A"], parts["B"], parts["D"]
    for piece, seam in [(front, "shoulder_right"), (front, "armhole_right"),
                        (back, "shoulder"), (sleeve, "side_right")]:
        midpoint = LineString(piece["seams"][seam]).interpolate(.5, normalized=True)
        assert midpoint.distance(piece["cut"].boundary) == pytest.approx(3, abs=1e-8)
    for piece in [front, back]:
        neck = piece["folds"]["neck"]
        segment = LineString(neck[len(neck) // 3:len(neck) // 3 + 2])
        midpoint = segment.interpolate(.5, normalized=True)
        assert midpoint.distance(piece["cut"].boundary) == pytest.approx(2, abs=1e-8)
    assert Point(0, spec["design"]["body_length"]).distance(
        front["cut"].boundary) == pytest.approx(4)
    assert Point(0, spec["body"]["sleeve_inseam"]).distance(
        sleeve["cut"].boundary) == pytest.approx(4)
    closure_midpoint = LineString(back["folds"]["back"]).interpolate(.5, normalized=True)
    assert closure_midpoint.distance(back["cut"].boundary) == pytest.approx(5)


@pytest.mark.parametrize("key", list("ABCDE"))
def test_hems_fold_onto_matching_cut_side_boundaries(key, parts, spec):
    piece = parts[key]
    fold_name = "hem" if key in "ABC" else "cuff"
    depth = spec["design"]["hem_allowance" if key in "ABC" else "cuff_allowance"]
    fold_y = piece["folds"][fold_name][0][1]
    allowance = piece["cut"].intersection(box(-1000, fold_y, 1000, fold_y + depth))
    folded = affinity.scale(allowance, 1, -1, origin=(0, fold_y))
    receiving_strip = piece["cut"].intersection(box(-1000, fold_y - depth, 1000, fold_y))
    assert folded.symmetric_difference(receiving_strip).area < 1e-8


def test_neckline_length_excludes_back_overlap_and_matches_curve(parts, spec, pattern):
    # Independent analytic arc length of y=d*(1-(x/n)^2), 0 <= x <= n.
    n = spec["body"]["neck"] / 4

    def half_arc(depth):
        k = 2 * depth / n
        return n / 2 * (math.sqrt(1 + k * k) + math.asinh(k) / k)

    expected = 2 * (half_arc(spec["design"]["front_neck_depth"])
                    + half_arc(spec["design"]["back_neck_depth"]))
    actual = line_length(parts["A"]["folds"]["neck"])
    for key in "BC":
        actual += line_length(parts[key]["folds"]["neck"][1:])
    assert actual == pytest.approx(expected, abs=.001)
    assert actual == pytest.approx(pattern["dimensions"]["neck_opening"], abs=1e-9)
    assert 38.87 < actual < 38.88


def test_svg_is_a4_with_unscaled_calibration_and_all_piece_annotations(spec):
    svg = ET.fromstring(mod.render(spec))
    assert svg.attrib["width"] == "210mm"
    assert svg.attrib["height"] == "297mm"
    assert list(map(float, svg.attrib["viewBox"].split())) == [0, 0, 210, 297]
    groups = {g.attrib["id"]: g for g in svg.findall(".//s:g[@id]", SVG_NS)}
    assert set(groups) == {f"piece-{key}" for key in "ABCDE"}
    outlines = []
    for group in groups.values():
        outline = svg_points(group.find("s:polyline", SVG_NS))
        outlines.append(LineString(outline))
        for x, y in outline:
            assert 12 <= x <= 198
            assert 12 <= y <= 285
        arrows = group.findall("s:line[@marker-start][@marker-end]", SVG_NS)
        assert len(arrows) == 2
        vertical, horizontal = arrows
        assert float(vertical.attrib["x1"]) == float(vertical.attrib["x2"])
        assert float(vertical.attrib["y1"]) != float(vertical.attrib["y2"])
        assert float(horizontal.attrib["y1"]) == float(horizontal.attrib["y2"])
        assert float(horizontal.attrib["x1"]) != float(horizontal.attrib["x2"])
        text = " ".join(group.itertext())
        assert all(label in text for label in ["grain", "stretch", "cut 1", "S", "U"])
    for i, first in enumerate(outlines):
        assert all(first.distance(other) >= 8 for other in outlines[i + 1:])
    square = svg.find(".//s:rect[@id='calibration-square']", SVG_NS)
    assert float(square.attrib["width"]) == 50
    assert float(square.attrib["height"]) == 50
    lines = [svg_points(element) for element in svg.findall(".//s:polyline", SVG_NS)]
    assert any(len(points) == 2 and points[0][1] == points[1][1]
               and math.isclose(math.dist(*points), 100, abs_tol=1e-8)
               for points in lines)


def test_grain_arrows_lie_in_each_finished_piece(pattern):
    for piece in pattern["pieces"]:
        grain = LineString([(piece["grain_x"], 13), (piece["grain_x"], 24)])
        assert piece["finished"].covers(grain)


def test_oversize_custom_measurements_are_rejected_instead_of_scaled(spec):
    spec["body"]["sleeve_inseam"] = 100
    with pytest.raises(ValueError, match="A4 layout; do not shrink"):
        mod.draft(spec)


def test_reference_height_does_not_scale_drafted_geometry(spec):
    first = mod.draft(spec)
    changed = deepcopy(spec)
    changed["reference"]["specimen_height"] = 152.4
    second = mod.draft(changed)
    assert all(a["cut"].equals(b["cut"])
               for a, b in zip(first["pieces"], second["pieces"]))


@pytest.mark.parametrize("section,key", [
    ("body", key) for key in ["chest", "neck", "hip", "sleeve_inseam",
                             "sleeve_clearance", "collar_to_waist",
                             "underarm_to_waist", "shoulder_to_cuff"]
] + [
    ("design", key) for key in ["body_length", "chest_ease", "hip_ease",
                               "sleeve_ease", "seam_allowance", "neck_turnunder",
                               "hem_allowance", "cuff_allowance", "back_turnunder",
                               "back_overlap", "front_neck_depth", "back_neck_depth"]
])
def test_numeric_measurements_and_design_controls_are_finite_positive(section, key, spec):
    for bad in [0, -1, float("nan"), float("inf"), -float("inf"), True, "35", None]:
        invalid = deepcopy(spec)
        invalid[section][key] = bad
        with pytest.raises(ValueError, match=rf"{section}\.{key}"):
            mod.draft(invalid)


@pytest.mark.parametrize("section,key,value,message", [
    ("design", "body_length", 20, "dimensions are incompatible"),
    ("body", "neck", 80, "dimensions are incompatible"),
    ("design", "front_neck_depth", 18, "dimensions are incompatible"),
    ("design", "neck_turnunder", 8, "minimum neckline radius"),
    ("design", "cuff_allowance", 35, "cuff too deep"),
    ("design", "back_turnunder", 3, "does not reach centre back"),
])
def test_incompatible_construction_dimensions_fail_before_export(section, key, value, message, spec):
    spec[section][key] = value
    with pytest.raises(ValueError, match=message):
        mod.draft(spec)


def test_command_entry_point_exposes_the_current_draft(monkeypatch, spec):
    monkeypatch.syspath_prepend(str(TOOLS))
    wrapper = importlib.import_module("doll_top")
    assert len(wrapper.pieces(spec)) == 5
    assert wrapper.render(spec).startswith('<svg xmlns=')


def test_pdf_keeps_four_a4_pages_and_vector_pattern_scale(tmp_path, monkeypatch, pattern):
    # Local imports leave purely geometric test collection independent of the
    # optional print module. The dev/print environment supplies these modules.
    from pypdf import PdfReader

    monkeypatch.syspath_prepend(str(TOOLS))
    make_pdf = importlib.import_module("chelsea_print").make_pdf
    output = tmp_path / "chelsea.pdf"
    make_pdf(pattern, output)
    reader = PdfReader(output)
    points_per_mm = 72 / 25.4
    assert len(reader.pages) == 4
    for page in reader.pages:
        assert float(page.mediabox.width) == pytest.approx(210 * points_per_mm, abs=.02)
        assert float(page.mediabox.height) == pytest.approx(297 * points_per_mm, abs=.02)

    rectangles, segments, closed_paths = [], [], []
    current_path = []
    explicitly_closed = False

    def visit(operator, operands, cm, _tm):
        nonlocal current_path, explicitly_closed

        def transformed(x, y):
            x, y = float(x), float(y)
            return (x * cm[0] + y * cm[2] + cm[4],
                    x * cm[1] + y * cm[3] + cm[5])

        if operator == b"re":
            _, _, width, height = map(float, operands)
            rectangles.append((math.hypot(width * cm[0], width * cm[1]),
                               math.hypot(height * cm[2], height * cm[3])))
        elif operator == b"m":
            current_path = [transformed(*operands)]
            explicitly_closed = False
        elif operator == b"l":
            point = transformed(*operands)
            if current_path:
                segments.append((current_path[-1], point))
            current_path.append(point)
        elif operator == b"h":
            explicitly_closed = True
        elif operator in [b"S", b"s", b"B", b"b", b"B*", b"b*"]:
            if len(current_path) >= 4 and (explicitly_closed
                    or math.dist(current_path[0], current_path[-1]) < 1e-6):
                closed_paths.append(current_path)
            current_path = []
            explicitly_closed = False

    page_text = reader.pages[0].extract_text(visitor_operand_before=visit)
    for key in "ABCDE":
        assert re.search(rf"\b{key}\s*[/|:\-–—]", page_text), page_text
    # A rectangle may use PDF's `re` operator or four explicit line segments.
    for path in closed_paths:
        corners = path[:-1] if path[0] == path[-1] else path
        if len(corners) != 4:
            continue
        edges = list(zip(corners, corners[1:] + corners[:1]))
        if all(abs(a[0] - b[0]) < 1e-6 or abs(a[1] - b[1]) < 1e-6
               for a, b in edges):
            xs, ys = zip(*corners)
            rectangles.append((max(xs) - min(xs), max(ys) - min(ys)))
    assert any(abs(w - 50 * points_per_mm) < .02
               and abs(h - 50 * points_per_mm) < .02 for w, h in rectangles)
    assert any(abs(math.dist(start, end) - 100 * points_per_mm) < .02
               for start, end in segments)
    # Compare printed outlines, including both copies, to actual cut geometry:
    # calibration alone would miss pieces scaled independently on the page.
    printed_bounds = []
    for path in closed_paths:
        xs, ys = zip(*path)
        printed_bounds.append((max(xs) - min(xs), max(ys) - min(ys)))
    for piece in pattern["pieces"]:
        x0, y0, x1, y1 = piece["cut"].bounds
        expected = ((x1 - x0) * points_per_mm, (y1 - y0) * points_per_mm)
        match = next((i for i, size in enumerate(printed_bounds)
                      if all(abs(a - b) < .02 for a, b in zip(size, expected))), None)
        assert match is not None, f"Unscaled PDF cut outline missing for {piece['key']}"
        printed_bounds.pop(match)
