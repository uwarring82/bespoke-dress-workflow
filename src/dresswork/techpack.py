"""Atelier hand-over (Technikmappe) in German, as Markdown."""

from __future__ import annotations

from .measurements import LABELS_DE, NUMERIC_FIELDS
from .pattern import Pattern
from .pattern.layout import LayoutResult

NECKLINE_DE = {"bateau": "U-Boot-Ausschnitt", "scoop": "runder Ausschnitt", "v": "V-Ausschnitt"}
SEG_DE = {"waist": "Taille", "side": "Seite", "shoulder": "Schulter", "hem": "Saum"}
DART_DE = {"front_waist_dart": "Taillenabnäher vorne", "back_waist_dart": "Taillenabnäher hinten",
           "bust_dart": "Brustabnäher", "skirt_front_dart": "Rockabnäher vorne",
           "skirt_back_dart": "Rockabnäher hinten"}


def dart_de(name: str) -> str:
    base = name.rstrip("0123456789")
    num = name[len(base):]
    return DART_DE.get(base, name) + (f" {num}" if num else "")


SKIRT_DE = {"circle": "Tellerrock", "gathered": "gekräuselter Rock", "pencil": "Bleistiftrock"}


def _fmt(v: float) -> str:
    return f"{v:.1f}".replace(".", ",")


def _signed(v: float) -> str:
    return f"{v:+.2f}".replace(".", ",")


def skirt_label(p: Pattern) -> str:
    s = p.design.skirt
    if s.style == "circle":
        frac = {1.0: "ganzer Teller", 0.75: "Dreiviertel-Teller", 0.5: "halber Teller"}.get(
            s.fullness, f"{s.fullness:g}-Teller")
        return f"{SKIRT_DE['circle']} ({frac}, {s.panels} Bahnen)"
    if s.style == "gathered":
        return f"{SKIRT_DE['gathered']} (Kräuselverhältnis {s.fullness:g}, {s.panels} Bahnen)"
    return f"{SKIRT_DE['pencil']} (Verjüngung {_fmt(s.hem_taper)} cm je Naht am Saum)"


def render(p: Pattern, layout: LayoutResult, build_id: str, files: dict[str, str]) -> str:
    d, m, f = p.design, p.measurements, p.frame
    nl = d.bodice.neckline
    lines = [
        f"# Technikmappe – {d.title}",
        "",
        f"*Build `{build_id}` · Maßsatz `{m.label}` · Entwurf zur Abstimmung mit dem Atelier*",
        "",
        "> Der beiliegende Schnitt ist eine vereinfachte, nachvollziehbare Grundkonstruktion "
        "(Regeln in `src/dresswork/pattern/`). Er dient der Verständigung über Proportionen und "
        "Details. Das Atelier konstruiert bzw. korrigiert nach eigenem System; maßgeblich ist "
        "die Anprobe am Nessel-Probeteil.",
        "",
        "## 1 Entwurf",
        "",
        f"- 3D-Vorschau: `{files.get('preview', 'preview.html')}` (im Browser öffnen, drehbar)",
        f"- Schnittbogen 1:1: `{files.get('pattern', 'pattern.svg')}`",
        "",
        "| Merkmal | Ausführung |",
        "|---|---|",
        f"| Silhouette | Tailliertes Oberteil mit Taillennaht, {skirt_label(p)} |",
        f"| Ausschnitt | {NECKLINE_DE[nl.style]}, vorne {_fmt(nl.front_depth)} cm / hinten "
        f"{_fmt(nl.back_depth)} cm unter Halspunkt, Halspunkt {_fmt(nl.widen)} cm nach außen verlegt |",
        f"| Armausschnitt | ärmellos, Schulterpunkt {_fmt(d.bodice.armhole_cut_in)} cm eingerückt |",
        f"| Rocklänge ab Taille | {_fmt(d.skirt.length)} cm (Knielänge der Trägerin: {_fmt(m.waist_to_knee)} cm) |",
        f"| Petticoat | {'ja, separat' if d.skirt.petticoat else 'nein'} |",
        f"| Gürtel | {f'{_fmt(d.belt.width)} cm, Farbe {d.belt.color}' if d.belt else 'kein'} |",
        f"| Verschluss | {d.closure} |",
        f"| Futter | {d.lining} |",
        "",
        "## 2 Maße (cm)",
        "",
        "| Maß | Körper | Zugabe | Fertigmaß |",
        "|---|---:|---:|---:|",
    ]
    ease = {"bust": d.bodice.ease_bust, "waist": d.bodice.ease_waist, "hip": d.skirt.ease_hip}
    for k in NUMERIC_FIELDS:
        v = getattr(m, k)
        e = ease.get(k)
        lines.append(f"| {LABELS_DE[k]} | {_fmt(v)} | {_fmt(e) if e is not None else '–'} | "
                     f"{_fmt(v + e) if e is not None else '–'} |")
    lines += [
        "",
        f"Konstruktionswerte: Armlochtiefe {_fmt(f.armhole_depth)} cm (Brust/10 + 10,5), "
        f"halsnahe Breite {_fmt(f.neck_width)} cm (Hals/6 + 0,5), Brustpunkt "
        f"{_fmt(f.bust_point[0])} cm von vorderer Mitte, {_fmt(f.bust_point[1])} cm unter Halspunkthöhe.",
        "",
        "## 3 Stoff",
        "",
        f"- **{d.fabric.name}** – {d.fabric.composition}, {d.fabric.weight_gsm:g} g/m², "
        f"Breite {d.fabric.width_cm:g} cm, Farbe {d.fabric.color}",
        f"- {d.fabric.notes}" if d.fabric.notes else "",
        f"- Verbrauch Oberstoff (Schätzung): **{_fmt(layout.length_m_rounded)} m** bei "
        f"{d.fabric.width_cm:g} cm Breite, inkl. 15 % Zuschlag und 20 cm für Besätze; ohne Futter. "
        "Das Atelier legt das endgültige Lagebild fest.",
        "",
        "## 4 Schnittteile",
        "",
        "| Teil | Zuschnitt | Nahtzugabe | Hauptmaße (Nahtlinie) |",
        "|---|---|---|---|",
    ]
    for pc in p.pieces:
        dims = []
        for name in ("waist", "side", "shoulder", "hem"):
            try:
                dims.append(f"{SEG_DE[name]} {_fmt(pc.length(name))}")
            except KeyError:
                pass
        darts = ", ".join(f"{dart_de(dd.name)} {_fmt(dd.intake)}" for dd in pc.darts)
        if darts:
            dims.append(f"Abnäher: {darts}")
        sa = (f"{_fmt(d.seam_allowance)} cm, Saum {_fmt(d.hem_allowance)} cm" if "skirt" in pc.key
              else f"{_fmt(d.seam_allowance)} cm")
        if pc.on_fold:
            sa += ", Bruchkante ohne"
        lines.append(f"| {pc.name} | {pc.cut} | {sa} | {'; '.join(dims)} |")
    lines += [
        "",
        "## 5 Konsistenzprüfungen (automatisch)",
        "",
        "| Prüfung | A | B | Differenz | Status |",
        "|---|---:|---:|---:|---|",
    ]
    for c in p.checks:
        lines.append(f"| {c.name} | {_fmt(c.a)} | {_fmt(c.b)} | {_signed(c.diff)} | {'✓' if c.ok else '✗ prüfen'} |")
    lines += [
        "",
        "## 6 Verarbeitungshinweise",
        "",
        "- Ecken der Nahtzugaben gerade (eckig) zuschneiden; der Bogen zeigt sie gerundet.",
        "- Taillenabnäher Rock und Oberteil fluchten lassen." if d.skirt.style == "pencil" else
        "- Taillennaht mit Formband stabilisieren (Schrägfadenbereiche des Rocks).",
    ]
    lines += [f"- {n}" for n in d.notes]
    lines += [
        "",
        "## 7 Anproben-Plan",
        "",
        "1. Nessel-Probeteil (Oberteil + Rockansatz) – Passform Brust, Taille, Schulter, Ausschnittlage",
        "2. Korrekturen ins Protokoll (`specs/fittings/TEMPLATE.yaml`), Neuaufbau des Schnitts",
        "3. Zuschnitt Oberstoff, 1. Anprobe (geheftet) – Länge, Gürtelhöhe, Armausschnitt",
        "4. 2. Anprobe – Saumlänge (Tellerrock vorher 24 h hängen lassen)",
        "5. Fertigstellung, Abnahme",
        "",
        "## 8 Offene Fragen an das Atelier",
        "",
        "- Termin- und Preisrahmen für Probeteil, Anproben und Fertigung",
        "- Stoffbeschaffung über das Atelier oder durch uns (Muster vorab)",
        "- Empfehlung Futter und Verschluss",
        "",
    ]
    return "\n".join(l for l in lines if l is not None)
