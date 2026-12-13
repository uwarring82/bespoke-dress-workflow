"""Rebuild the dated Chelsea photo comparison and deferred-fitting A4 worksheet.

This supplement preserves the frozen reference pattern. It does not derive
circumferences from photographs or turn the AI visualization into fit evidence.
Run with the project's print dependencies installed; no network access is used.
"""
from __future__ import annotations

import argparse
from datetime import date
import hashlib
import importlib.util
import json
import math
from pathlib import Path
from xml.sax.saxutils import escape

import yaml
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph


ROOT = Path(__file__).resolve().parents[1]
A4 = (210.0, 297.0)
INK = "#263440"
MUTED = "#59666A"
TEAL = "#246573"
FOLD = "#9A532F"
TRIAL = "#46714F"
LINE = "#CDD5D5"
PALE = "#F1F6F5"
WARM = "#F8F1E7"
REMOTE = "https://github.com/uwarring82/bespoke-dress-workflow"
PUBLISHED = "https://uwarring82.github.io/bespoke-dress-workflow/"


def _git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def load_inputs(review_path: Path):
    """Authenticate the dated inputs before invoking the unchanged generator."""
    review_bytes = review_path.read_bytes()
    review = json.loads(review_bytes)
    if review.get("schema") != "dresswork/doll-photo-review/v1" or review.get("units") != "mm":
        raise ValueError("a dresswork/doll-photo-review/v1 review in mm is required")
    if review.get("physical_fit_validated") is not False:
        raise ValueError("this dated supplement requires the original unvalidated-fit status")
    expected_paths = {"specs/dolls/chelsea.yaml", "tools/chelsea_pattern.py"}
    if set(review["reference_git_blobs"]) != expected_paths:
        raise ValueError("the review must authenticate both frozen baseline inputs")
    for relative, expected in review["reference_git_blobs"].items():
        actual = _git_blob_sha((ROOT / relative).read_bytes())
        if actual != expected:
            raise ValueError(f"frozen reference changed: {relative}: {actual} != {expected}")
    spec = yaml.safe_load((ROOT / "specs/dolls/chelsea.yaml").read_text(encoding="utf-8"))
    loader = importlib.util.spec_from_file_location("chelsea_reference", ROOT / "tools/chelsea_pattern.py")
    module = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(module)
    pattern = module.draft(spec)
    for key, expected in review["reference_finished_dimensions"].items():
        if not math.isclose(pattern["dimensions"][key], expected, rel_tol=0, abs_tol=1e-8):
            raise ValueError(f"review and authenticated pattern disagree: {key}")
    if spec["body"] != review["reference_body"]:
        raise ValueError("review body values disagree with the authenticated reference")
    visual = review["visualization"]
    if hashlib.sha256((ROOT / visual["path"]).read_bytes()).hexdigest() != visual["sha256"]:
        raise ValueError("AI concept image does not match the reviewed asset")
    if visual["fit_evidence"] is not False or visual["dimensions_guaranteed"] is not False:
        raise ValueError("the concept image must remain explicitly unvalidated")
    if not 0 < review["fit_trial"]["sleeve_seam_mm"] < pattern["dimensions"]["sleeve_length"]:
        raise ValueError("the reversible cuff trial must lie inside the reference length")
    return review, pattern, hashlib.sha256(review_bytes).hexdigest()


class Page:
    """Small top-origin millimetre drawing helper; paragraphs have checked bounds."""

    def __init__(self, pdf):
        self.c = pdf

    def text(self, x, y, value, size=9, bold=False, color=INK, align="left"):
        self.c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        self.c.setFillColor(HexColor(color))
        draw = {"left": self.c.drawString, "center": self.c.drawCentredString,
                "right": self.c.drawRightString}[align]
        draw(x * mm, (A4[1] - y) * mm, str(value))

    def para(self, x, top, width, value, size=9, leading=4.2, bold=False,
             color=INK, bottom=None):
        style = ParagraphStyle("local", fontName="Helvetica-Bold" if bold else "Helvetica",
                               fontSize=size, leading=leading * mm, textColor=HexColor(color))
        paragraph = Paragraph(escape(value).replace("\n", "<br/>"), style)
        _, height = paragraph.wrap(width * mm, 300 * mm)
        end = top + height / mm
        if bottom is not None and end > bottom + 1e-7:
            raise ValueError(f"paragraph overflows {bottom:g} mm: {value}")
        paragraph.drawOn(self.c, x * mm, (A4[1] - top) * mm - height)
        return end

    def line(self, x1, y1, x2, y2, color=LINE, width=.25, dash=()):
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(width * mm)
        self.c.setDash([n * mm for n in dash])
        self.c.line(x1 * mm, (A4[1] - y1) * mm, x2 * mm, (A4[1] - y2) * mm)
        self.c.setDash([])

    def rect(self, x, y, width, height, fill=None, stroke=LINE, thickness=.25):
        self.c.setStrokeColor(HexColor(stroke))
        self.c.setLineWidth(thickness * mm)
        if fill:
            self.c.setFillColor(HexColor(fill))
        self.c.rect(x * mm, (A4[1] - y - height) * mm, width * mm, height * mm,
                    fill=bool(fill), stroke=True)

    def link(self, x, y, label, url, size=8.2, bold=False):
        self.text(x, y, label, size, bold, TEAL)
        length = stringWidth(label, "Helvetica-Bold" if bold else "Helvetica", size)
        self.c.linkURL(url, (x * mm, (A4[1] - y) * mm - 1,
                            x * mm + length, (A4[1] - y) * mm + size), relative=0)

    def header(self, section, title, subtitle):
        self.text(14, 15, f"DRESSWORK / CHELSEA / {section}", 8, color=MUTED)
        self.text(14, 26, title, 21, True)
        self.para(14, 31, 182, subtitle, 9.1, 4.1, bottom=41)

    def footer(self, number, reviewed):
        self.line(14, 281, 196, 281)
        self.text(14, 287, f"Reference retained | {reviewed} | Physical fit unverified", 7.7, color=MUTED)
        self.text(196, 287, f"{number} / 2", 8, color=MUTED, align="right")

    def table(self, x, top, widths, headers, rows, row_height=11):
        total = sum(widths)
        self.rect(x, top, total, 10, PALE)
        offset = x
        for width, label in zip(widths, headers):
            self.para(offset + 2.5, top + 2, width - 5, label, 8.3, 3.4, True, bottom=top + 9.2)
            offset += width
        y = top + 10
        for row in rows:
            offset = x
            for width, value in zip(widths, row):
                self.para(offset + 2.5, y + 2, width - 5, value, 8.8, 3.7, bottom=y + row_height - 1)
                offset += width
            self.line(x, y + row_height, x + total, y + row_height, width=.18)
            y += row_height
        return y


def _range(values):
    return "-".join(f"{v:g}" for v in values)


def comparison_page(p, review, pattern):
    b = pattern["spec"]["body"]
    dm = pattern["dimensions"]
    obs = review["photo_observations"]["summary_mm"]
    sources = {source["id"]: source for source in review["external_sources"]}
    reviewed = date.fromisoformat(review["review_date"]).strftime("%d %b %Y")
    p.header("FIT COMPARISON", "Chelsea: winter knit fit",
             f"Two supplied photographs | Reviewed {reviewed} | All dimensions below in millimetres")
    p.rect(14, 43, 182, 34, PALE)
    p.text(19, 51, "THE PROPOSED WINTER LOOK", 9.1, True, TEAL)
    p.para(19, 55, 119, "Warm off-white, fine stretch-knit long sleeves with a full back opening. "
           "This workflow sews knitted fabric; it is not a stitch-and-row knitting pattern.",
           9, 4.1, bottom=68)
    p.link(19, 73, "View the AI front/back concept - appearance only; fit unverified",
           PUBLISHED + "render/chelsea-photo-knit-preview.png", 8)
    p.line(143, 48, 143, 72)
    p.text(149, 51, "FIT STATUS", 8, True, MUTED)
    p.para(149, 55, 41, "Physical trial pending.\nReference pattern retained.", 9.2, 4.4, True, bottom=69)
    p.link(149, 73, "Deferred tasks: issue #1", review["pending_issue"], 8)

    rows = [
        ("Height, excluding hair", f"{pattern['spec']['reference']['specimen_height']:g} source specimen",
         f"{_range(obs['crown_to_toe_apparent_front'])} apparent height"),
        ("Shoulder to wrist / cuff", f"{b['shoulder_to_cuff']:g} source shoulder-to-cuff",
         f"{_range(obs['shoulder_to_wrist'])} to wrist"),
        ("Underarm to wrist / cuff", f"{b['sleeve_inseam']:g} source cuff; {dm['sleeve_length']:g} sleeve seam",
         f"{_range(obs['underarm_to_wrist_projected'])} projected to wrist"),
        ("High shoulder to hem / hip", f"{dm['body_length']:g} finished top length",
         f"{_range(obs['high_shoulder_to_upper_hip'])} to upper hip"),
        ("Chest / hip / neck girth", f"{b['chest']:g} / {b['hip']:g} / {b['neck']:g} source body",
         "Unknown from these views"),
        ("Arm / hand sleeve passage", f"{b['sleeve_clearance']:g} source; {dm['cuff_circumference']:g} finished cuff",
         "Direct loop check required"),
    ]
    p.table(14, 85, [66, 65, 51], ["Body or garment quantity", "Reference / finished draft", "Photograph / target"], rows,
            row_height=12.5)
    p.para(14, 177, 182,
           "Photo values are approximate projections, not direct measurements or confidence intervals. "
           "The tape and doll are at different heights. Cuff and wrist endpoints differ; a shorter wrist "
           "projection does not prove a specific sleeve correction. Do not scale the whole pattern by height.",
           8.8, 4.1, bottom=197)

    p.rect(14, 201, 182, 25, WARM)
    p.text(19, 208, "EXACT FINISHED REFERENCE TOP", 8.8, True, FOLD)
    p.text(19, 214, f"Chest {dm['closed_chest']:g} | Hem {dm['closed_hem']:g} | Cuff {dm['cuff_circumference']:g} | "
           f"Neckline about {dm['neck_opening']:.1f} | Body length {dm['body_length']:g}", 9)
    p.text(19, 220, f"Back overlap {dm['back_overlap']:g}; sleeve attachment {dm['armhole_depth']:g} + "
           f"{dm['armhole_depth']:g}. Reference sleeve cutting rectangle: 40 x 42 mm.", 8.8)

    wood = sources["chelly_wood"]["measurements_mm"]
    char = sources["char_caywood"]["converted_mm"]
    p.text(14, 236, "Published specimens: height / chest / hips", 10.2, True)
    p.link(14, 243, f"Chelly Wood: {wood['height']:g} / {wood['chest']:g} / {wood['hip']:g}",
           sources["chelly_wood"]["url"], 8.6)
    p.link(102, 243, f"Char Caywood: {char['height']:g} / {char['chest']:g} / {char['hip']:g}",
           sources["char_caywood"]["url"], 8.6)
    nominal = sources["mattel_hxm95"]
    p.text(14, 250, f"Mattel HXM95: nominal {nominal['nominal_height_in']:g} in ({nominal['nominal_height_mm']:g} mm); a different product.", 8.5)
    p.text(14, 256, "Different specimens and endpoints: do not average these into measurements of your doll.", 8.4, color=MUTED)
    p.link(14, 266, "Source definitions: manufacturer and independent measurements",
           PUBLISHED + "docs/chelsea-sizing-sources.html", 8.2)
    p.link(14, 273, "Read the full photo comparison online",
           PUBLISHED + "docs/chelsea-photo-fit.html", 8.2)
    p.link(130, 273, "Frozen original profile", REMOTE + "/blob/" + review["reference_commit"] + "/specs/dolls/chelsea.yaml", 8)
    p.footer(1, reviewed)


def worksheet_page(p, review, pattern):
    dm = pattern["dimensions"]
    design = pattern["spec"]["design"]
    reviewed = date.fromisoformat(review["review_date"]).strftime("%d %b %Y")
    trial = review["fit_trial"]["sleeve_seam_mm"]
    reference = dm["sleeve_length"]
    sa, cuff = design["seam_allowance"], design["cuff_allowance"]
    sleeve = next(piece for piece in pattern["pieces"] if piece["key"] == "D")
    x0, y0, x1, y1 = sleeve["cut"].bounds
    cut_width, cut_length = x1 - x0, y1 - y0
    p.header("DEFERRED FITTING", "Measure, then test the cuff",
             "Worksheet for a later fitting. No measurements are required now. Keep this with the original cutting sheet.")
    p.link(14, 43, "github.com/uwarring82/bespoke-dress-workflow/issues/1", review["pending_issue"], 8.2)

    p.table(14, 48, [123, 59], ["Measure on this doll, in mm", "Record when ready"], [
        ("Chest circumference over the molded top", "____________ mm"),
        ("Maximum hips / intended body-hem circumference", "________ / ________"),
        ("Neck circumference at the garment neckline", "____________ mm"),
        ("Hand-passage loop, left / right (no force)", "________ / ________"),
        ("Underarm to desired cuff end, left / right", "________ / ________"),
        ("Shoulder to desired cuff / shoulder to desired hem", "________ / ________"),
    ], row_height=8)
    p.text(14, 113, "Fabric / stretch: ______________________   Doll ID / date: ______________________", 8.7)
    p.text(14, 121, "Check both hands, shoulder placement and back closure in the assembled scrap top.", 8.7, color=MUTED)

    p.text(14, 133, "Reversible sleeve trial - actual size", 12, True)
    p.text(14, 140, "Use the reference sleeve. Do not trim the extension before fitting.", 9.1, True, FOLD)
    left, top = 20, 148
    attach_y = top + sa
    ref_y, trial_y = attach_y + reference, attach_y + trial
    # 1:1 vector geometry, from the authenticated baseline rather than an image.
    p.rect(left, top, cut_width, cut_length, stroke=INK, thickness=.35)
    p.line(left + sa, top, left + sa, top + cut_length, TEAL, .23, (1.7, 1))
    p.line(left + cut_width - sa, top, left + cut_width - sa, top + cut_length, TEAL, .23, (1.7, 1))
    p.line(left, attach_y, left + cut_width, attach_y, TEAL, .25, (1.7, 1))
    p.line(left, ref_y, left + cut_width, ref_y, FOLD, .28, (3, 1, .5, 1))
    p.line(left, trial_y, left + cut_width, trial_y, TRIAL, .28, (1, 1))
    p.text(left + cut_width / 2, attach_y + 7, "SLEEVE", 7.7, True, align="center")
    p.text(left + cut_width / 2, attach_y + 12, f"{cut_width:g} x {cut_length:g} mm", 8.6, align="center")
    p.text(left + cut_width / 2, attach_y + 18, "stretch across", 6.8, color=MUTED, align="center")
    p.line(left + 8, attach_y + 21, left + cut_width - 8, attach_y + 21, MUTED, .2)
    p.text(68, 153, f"Attachment seam: {sa:g} mm below the top cut edge", 8.6, color=TEAL)
    p.text(68, 160, f"Cut width = {dm['sleeve_circumference']:g} + {sa:g} + {sa:g} = {cut_width:g} mm", 8.6)
    p.text(68, 167, f"Cut length = {reference:g} + {sa:g} attachment + {cuff:g} cuff = {cut_length:g} mm", 8.6)
    p.line(left + cut_width, trial_y, 66, trial_y, TRIAL, .25, (1, 1))
    p.text(68, trial_y + 1, f"{trial:g} mm optional basted fold, measured from attachment", 8.3, color=TRIAL)
    p.line(left + cut_width, ref_y, 66, ref_y, FOLD, .25, (3, 1, .5, 1))
    p.text(68, ref_y + 1, f"{reference:g} mm reference cuff fold; {cuff:g} mm below it to cut edge", 8.3, color=FOLD)
    p.para(14, 198, 182,
           f"Baste the {trial:g} mm fold with the full {reference - trial + cuff:g} mm extension retained inside. "
           "Keep sleeve width and attachment unchanged. Try it on with the body and shoulders assembled; "
           "the trial fold is not a validated final length.", 8.8, 4.1, bottom=216)

    confirmed_length = trial + sa + cuff
    p.para(14, 221, 120,
           f"Only if {trial:g} mm is confirmed by fitting: a new sleeve would be {cut_width:g} x {confirmed_length:g} mm "
           f"({trial:g} + {sa:g} attachment + {cuff:g} cuff). Do not cut that shorter version now.",
           8.8, 4.1, bottom=238)
    p.para(14, 242, 120, "PRINT A4 AT 100% / ACTUAL SIZE.\nDisable Fit / Shrink. Measure both calibration marks.",
           8.7, 4.2, True, bottom=254)
    p.rect(145, 220, 50, 50, stroke="#000000", thickness=.3)
    p.text(170, 241, "50 x 50 mm", 11, True, align="center")
    p.text(170, 248, "check BOTH axes", 7.5, align="center")
    p.line(15, 261, 115, 261, "#000000", .3)
    for tick in range(0, 101, 10):
        p.line(15 + tick, 259, 15 + tick, 263, "#000000", .25)
    p.text(15, 268, "0", 7.7)
    p.text(65, 268, "50", 7.7, align="center")
    p.text(115, 268, "100 mm", 7.7, align="right")
    p.text(14, 276, "Chosen cuff: ______ mm   Body hem: ______ mm   Hand knitting later? Record washed gauge first.", 7.8)
    p.footer(2, reviewed)


def make_pdf(review_path: Path, destination: Path):
    review, pattern, review_sha = load_inputs(review_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(destination), pagesize=(A4[0] * mm, A4[1] * mm),
                        invariant=1, pageCompression=1)
    pdf.setTitle("Chelsea winter knit: photo comparison and deferred fitting worksheet")
    pdf.setAuthor("Ulrich Warring project / OpenAI-assisted review")
    pdf.setSubject("Dated reference comparison; physical fit unverified; A4 actual-size sleeve trial")
    pdf.setCreator("dresswork / chelsea_photo_fit.py v1")
    pdf.setKeywords(f"review_sha256={review_sha}; baseline={review['reference_commit']}")
    pdf.setViewerPreference("PrintScaling", "None")
    page = Page(pdf)
    comparison_page(page, review, pattern)
    pdf.showPage()
    worksheet_page(page, review, pattern)
    pdf.showPage()
    pdf.save()
    return {"pages": 2, "page_mm": list(A4), "print_scale_percent": 100,
            "review_sha256": review_sha, "physical_fit_validated": False,
            "pdf_bytes": destination.stat().st_size}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, default=ROOT / "specs/dolls/chelsea-photo-review-2026-12-13.json")
    parser.add_argument("--out", type=Path, default=ROOT / "examples/chelsea-photo-fit-a4.pdf")
    args = parser.parse_args(argv)
    print(json.dumps(make_pdf(args.review, args.out), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
