"""Consistency tests: measurements, pattern geometry, 3D model, reproducibility."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np
import pytest
import yaml

from dresswork import measurements, model3d, spec
from dresswork.build import build
from dresswork.pattern import draft
from dresswork.pattern.layout import estimate
from dresswork.pattern.skirt import circle_geometry

ROOT = Path(__file__).resolve().parents[1]
M38 = ROOT / "specs/measurements/example-size-38.yaml"
GARMENT = ROOT / "specs/measurements/example-from-garment.yaml"
DESIGNS = ["new-look", "etui"]


@pytest.fixture(scope="module")
def m38():
    return measurements.load(M38)


def design(name):
    return spec.load_design(ROOT / f"specs/designs/{name}.yaml")


# --- measurements -----------------------------------------------------------
def test_example_measurements_valid(m38):
    assert measurements.validate(m38) == []


def test_garment_mode_subtracts_ease_and_applies_overrides():
    m = measurements.load(GARMENT)
    assert m.bust == pytest.approx(94.0 - 6.0)
    assert m.waist == pytest.approx(75.0 - 3.0)
    assert m.height == 170
    assert m.shoulder_length == pytest.approx(12.2)


def test_adjustments_are_applied(tmp_path):
    d = yaml.safe_load(M38.read_text())
    d["adjustments"] = {"waist": -1.0, "back_length": 0.5}
    m = measurements.from_dict(d)
    assert m.waist == pytest.approx(71.0)
    assert m.back_length == pytest.approx(42.0)


def test_implausible_measurements_rejected():
    d = yaml.safe_load(M38.read_text())
    d["body"]["waist"] = 95  # larger than bust
    with pytest.raises(measurements.MeasurementError):
        measurements.from_dict(d)


# --- pattern ----------------------------------------------------------------
@pytest.mark.parametrize("name", DESIGNS)
def test_all_seam_checks_pass(m38, name):
    p = draft(m38, design(name))
    failed = [(c.name, c.a, c.b) for c in p.checks if not c.ok]
    assert not failed, failed


@pytest.mark.parametrize("name", DESIGNS)
def test_pieces_closed_and_valid(m38, name):
    d = design(name)
    for piece in draft(m38, d).pieces:
        piece.check_closed()
        assert piece.polygon().is_valid, piece.key
        cut = piece.cut_polygon(d.seam_allowance)
        assert cut.is_valid and cut.geom_type == "Polygon", piece.key
        assert cut.area > piece.polygon().area, piece.key


@pytest.mark.parametrize("name", DESIGNS)
def test_darts_have_equal_legs(m38, name):
    for piece in draft(m38, design(name)).pieces:
        for dart in piece.darts:
            a, b = dart.leg_lengths
            assert a == pytest.approx(b, abs=1e-6), (piece.key, dart.name)


def test_seam_allowance_offset_is_correct(m38):
    """The cut line lies `sa` outside a straight seam (side seam of the back)."""
    d = design("etui")
    back = draft(m38, d).piece("bodice_back")
    cut = back.cut_polygon(d.seam_allowance)
    side = back.seg("side").pts
    mid = 0.5 * (side[0] + side[-1])
    from shapely.geometry import Point
    assert cut.exterior.distance(Point(mid)) == pytest.approx(d.seam_allowance, abs=0.02)


def test_circle_skirt_waist_matches_bodice(m38):
    p = draft(m38, design("new-look"))
    r, R = circle_geometry(p.frame.girth_waist, 1.0, 68.0)
    assert 2 * math.pi * r == pytest.approx(p.frame.girth_waist)
    assert R - r == pytest.approx(68.0)


def test_waist_suppression_scales_with_measurements(m38):
    d = design("etui")
    small = draft(m38, d)
    bigger = draft(measurements.with_changes(m38, bust=96.0), d)
    darts = lambda p: sum(dd.intake for pc in p.pieces[:2] for dd in pc.darts if dd.segment == "waist")
    assert darts(bigger) > darts(small)


@pytest.mark.parametrize("name", DESIGNS)
def test_fabric_estimate_plausible(m38, name):
    d = design(name)
    lay = estimate(draft(m38, d).pieces, d.fabric.width_cm, d.seam_allowance)
    assert 1.0 < lay.length_m_rounded < 6.0
    assert 0.1 < lay.utilisation < 0.95


# --- 3D model ---------------------------------------------------------------
def test_body_girths_match_measurements(m38):
    body = model3d.Body(m38)
    assert body.girth_exact(body.L.bust) == pytest.approx(m38.bust, abs=0.3)
    assert body.girth_exact(body.L.waist) == pytest.approx(m38.waist, abs=0.3)
    assert body.girth_exact(body.L.hip) == pytest.approx(m38.hip, abs=0.3)


@pytest.mark.parametrize("name", DESIGNS)
def test_dress_outside_body(m38, name):
    p = draft(m38, design(name))
    body = model3d.Body(m38)
    dress = model3d.Dress(p, body)
    phi = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    for h in np.linspace(body.L.form_bottom + 0.5, body.L.snp - 1.0, 40):
        hh = np.full_like(phi, h)
        assert np.all(dress.r(phi, hh) > body.r(phi, hh)), h


@pytest.mark.parametrize("name", DESIGNS)
def test_meshes_finite_and_indexed(m38, name):
    meshes, info = model3d.build(draft(m38, design(name)))
    names = {m.name for m in meshes}
    assert {"form", "dress"} <= names
    for m in meshes:
        assert np.isfinite(m.positions).all(), m.name
        assert m.faces.min() >= 0 and m.faces.max() < len(m.positions), m.name


def test_petticoat_widens_hem(m38):
    import dataclasses
    d = design("new-look")
    no_pc = dataclasses.replace(d, skirt=dataclasses.replace(d.skirt, petticoat=False))
    r_pc = model3d.Dress(draft(m38, d), model3d.Body(m38)).R_hem
    r_no = model3d.Dress(draft(m38, no_pc), model3d.Body(m38)).R_hem
    assert r_pc > r_no


# --- end to end -------------------------------------------------------------
def test_build_is_reproducible(tmp_path):
    def run(out):
        build(ROOT / "specs/designs/etui.yaml", M38, out)
        return {f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                for f in sorted(out.iterdir()) if f.name != "manifest.json"}
    a = run(tmp_path / "a")
    b = run(tmp_path / "b")
    assert a == b
    assert {"pattern.svg", "preview.html", "model.obj", "techpack.md", "summary.json"} <= set(a)
