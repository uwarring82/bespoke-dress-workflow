"""Check the published supplement's real PDF and its frozen input boundary."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import shutil

from pypdf import PdfReader
import pytest


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "specs/dolls/chelsea-photo-review-2026-12-13.json"
MODULE_SPEC = importlib.util.spec_from_file_location(
    "chelsea_photo_fit", ROOT / "tools/chelsea_photo_fit.py"
)
mod = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(mod)
POINTS_PER_MM = 72 / 25.4


@pytest.fixture(scope="module")
def worksheet(tmp_path_factory):
    directory = tmp_path_factory.mktemp("chelsea-photo-fit")
    destination = directory / "worksheet.pdf"
    mod.make_pdf(REVIEW, destination)
    return destination


def test_worksheet_rebuild_is_byte_identical(worksheet, tmp_path):
    rebuilt = tmp_path / "rebuilt.pdf"
    mod.make_pdf(REVIEW, rebuilt)
    assert rebuilt.read_bytes() == worksheet.read_bytes()
    assert rebuilt.read_bytes() == (ROOT / "examples/chelsea-photo-fit-a4.pdf").read_bytes()


def test_two_a4_pages_keep_calibration_and_sleeve_at_actual_size(worksheet):
    reader = PdfReader(worksheet)
    assert len(reader.pages) == 2
    assert reader.trailer["/Root"]["/ViewerPreferences"]["/PrintScaling"] == "/None"
    for page in reader.pages:
        assert float(page.mediabox.width) / POINTS_PER_MM == pytest.approx(210, abs=.002)
        assert float(page.mediabox.height) / POINTS_PER_MM == pytest.approx(297, abs=.002)

    rectangles, segments = [], []
    previous = None

    def visit(operator, operands, cm, _tm):
        nonlocal previous

        def transformed(x, y):
            x, y = float(x), float(y)
            return ((x * cm[0] + y * cm[2] + cm[4]) / POINTS_PER_MM,
                    (x * cm[1] + y * cm[3] + cm[5]) / POINTS_PER_MM)

        if operator == b"re":
            x, y, width, height = map(float, operands)
            lower_left = transformed(x, y)
            upper_right = transformed(x + width, y + height)
            rectangles.append((*lower_left,
                               upper_right[0] - lower_left[0],
                               upper_right[1] - lower_left[1]))
        elif operator == b"m":
            previous = transformed(*operands)
        elif operator == b"l":
            current = transformed(*operands)
            if previous is not None:
                segments.append((*previous, *current))
            previous = current
        elif operator in (b"n", b"S", b"s", b"B", b"b", b"B*", b"b*"):
            previous = None

    reader.pages[1].extract_text(visitor_operand_before=visit)
    # Check the emitted vectors and their positions, rather than dimensions
    # merely printed in labels or geometry constants in the builder.
    assert any(rect == pytest.approx((20, 107, 40, 42), abs=.002)
               for rect in rectangles), "40 x 42 mm reference sleeve outline missing"
    assert any(rect == pytest.approx((145, 27, 50, 50), abs=.002)
               for rect in rectangles), "50 x 50 mm calibration square missing"
    assert any(line == pytest.approx((15, 36, 115, 36), abs=.002)
               for line in segments), "100 mm calibration line missing"


def test_pdf_links_use_public_pages_and_immutable_reference(worksheet):
    reader = PdfReader(worksheet)
    links = {
        str(annotation.get_object()["/A"]["/URI"])
        for page in reader.pages
        for annotation in page.get("/Annots", [])
        if annotation.get_object().get("/A", {}).get("/S") == "/URI"
    }
    public = "https://uwarring82.github.io/bespoke-dress-workflow/"
    assert {
        public + "render/chelsea-photo-knit-preview.png",
        public + "docs/chelsea-sizing-sources.html",
        public + "docs/chelsea-photo-fit.html",
    } <= links
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    assert review["pending_issue"] in links
    assert ("https://github.com/uwarring82/bespoke-dress-workflow/blob/"
            + review["reference_commit"] + "/specs/dolls/chelsea.yaml") in links
    assert all(url.startswith("https://") for url in links)
    assert all("/feat/" not in url and not url.endswith(".md") for url in links)


@pytest.mark.parametrize("relative, message", [
    ("specs/dolls/chelsea.yaml", "frozen reference changed"),
    ("tools/chelsea_pattern.py", "frozen reference changed"),
    ("examples/chelsea-photo-knit-preview.png", "does not match the reviewed asset"),
])
def test_builder_rejects_modified_authenticated_inputs(relative, message, tmp_path, monkeypatch):
    # Tamper only with an isolated copy. The published review and baseline
    # files remain untouched even when a test fails.
    for path in ("specs/dolls/chelsea.yaml", "tools/chelsea_pattern.py",
                 "examples/chelsea-photo-knit-preview.png"):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, target)
    changed = tmp_path / relative
    changed.write_bytes(changed.read_bytes() + b"\n")
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    with pytest.raises(ValueError, match=message):
        mod.make_pdf(REVIEW, tmp_path / "must-not-build.pdf")
    assert not (tmp_path / "must-not-build.pdf").exists()
