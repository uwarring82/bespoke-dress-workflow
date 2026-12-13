"""Assemble the static project site from the reference builds.

    python tools/build_site.py            # expects build/<design>/ from `make reference`
    -> site/index.html, site/preview/*.html, site/pattern/*.html|svg|pdf|json,
       site/techpack/*.html, site/render/*.webp (if snapshots exist)

The site shows example measurements only. Never build it from private/.
"""

from __future__ import annotations

import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
SITE = ROOT / "site"
DESIGNS = [
    ("new-look", "Modell A", "New-Look", "Tailliertes Oberteil, ganzer Tellerrock über Petticoat, Gürtel"),
    ("etui", "Modell B", "Etui", "Tailliertes Oberteil, Bleistiftrock bis unters Knie"),
]

SUB_CSS = """
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#12151d);--ink:light-dark(#1b1e27,#eceae4);
--mute:light-dark(#5d6170,#a3a6b2);--navy:light-dark(#1f2a44,#c9d3ea);--red:light-dark(#a3272f,#e2626a);
--line:light-dark(#dfdbd2,#2b3040)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Figtree,system-ui,sans-serif;overflow-x:clip}
a{color:var(--red)}
.top{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:baseline;padding:18px max(5vw,16px);border-bottom:1px solid var(--line)}
.top a{text-decoration:none;font-weight:600}
main{max-width:980px;padding:24px max(5vw,16px) 64px}
h1,h2,h3{font-family:"Libre Bodoni",Georgia,serif;line-height:1.1;color:var(--navy)}
h1{font-size:clamp(28px,4vw,40px);text-wrap:balance}
h2{font-size:24px;margin-top:2em}
table{border-collapse:collapse;width:100%;font-size:14px;margin:12px 0}
th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:left;vertical-align:top}
td:not(:first-child){font-variant-numeric:tabular-nums}
blockquote{margin:16px 0;padding:10px 16px;border-left:3px solid var(--red);color:var(--mute)}
code{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:.9em;overflow-wrap:anywhere}
.scroll{overflow-x:auto}
@media(max-width:600px){table{font-size:13px}}
"""

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link href="https://fonts.googleapis.com/css2?family=Libre+Bodoni:wght@500;700&'
         'family=Figtree:wght@400;600;700&family=IBM+Plex+Mono&display=swap" rel="stylesheet">')


def subpage(title: str, body: str, links: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>{FONTS}<style>{SUB_CSS}</style></head>
<body><nav class="top"><a href="../index.html">← Übersicht</a>{links}</nav>
<main>{body}</main></body></html>
"""


def techpack_page(key: str, label: str) -> str:
    md = (BUILD / key / "techpack.md").read_text(encoding="utf-8")
    md = md.replace("`preview.html`", f"[3D-Vorschau](../preview/{key}.html)")
    md = md.replace("`pattern.svg`", f"[Schnittbogen](../pattern/{key}.html)")
    body = markdown.markdown(md, extensions=["tables"])
    body = body.replace("<table>", '<div class="scroll"><table>').replace("</table>", "</table></div>")
    links = (f'<a href="../preview/{key}.html">3D-Vorschau</a>'
             f'<a href="../pattern/{key}.html">Schnittbogen</a>')
    return subpage(f"Technikmappe {label}", body, links)


def pattern_page(key: str, label: str, title: str) -> str:
    body = f"""<h1>Schnittbogen {html.escape(label)}</h1>
<p>{html.escape(title)}. Maßstab 1:1 in Millimetern; ausgedruckt bei 100 % muss das Testquadrat 10 × 10 cm messen.
Durchgezogen: Schnittlinie inkl. Nahtzugabe · gestrichelt: Nahtlinie · rot: Stoffbruch.</p>
<p><a href="{key}.svg">SVG-Datei direkt öffnen</a></p>
<div class="scroll" style="border:1px solid var(--line);background:#fff">
<img src="{key}.svg" alt="Schnittbogen {html.escape(label)}" style="display:block;width:1400px;max-width:none">
</div>"""
    links = (f'<a href="../preview/{key}.html">3D-Vorschau</a>'
             f'<a href="../techpack/{key}.html">Technikmappe</a>')
    return subpage(f"Schnittbogen {label}", body, links)


def preview_page(key: str) -> str:
    s = (BUILD / key / "preview.html").read_text(encoding="utf-8")
    back = ('<a href="../index.html" style="display:inline-block;margin-bottom:8px;color:#2c5f7c;'
            'text-decoration:none">← Übersicht</a>')
    return s.replace('<div class="panel">', '<div class="panel">' + back, 1)


def main() -> int:
    missing = [k for k, *_ in DESIGNS if not (BUILD / k / "summary.json").exists()]
    if missing:
        print(f"missing builds: {missing} — run `make reference` first", file=sys.stderr)
        return 1
    if SITE.exists():
        shutil.rmtree(SITE)
    for sub in ("preview", "pattern", "techpack", "render"):
        (SITE / sub).mkdir(parents=True)

    cards = []
    for key, label, short, desc in DESIGNS:
        b = BUILD / key
        summary = json.loads((b / "summary.json").read_text(encoding="utf-8"))
        manifest = json.loads((b / "manifest.json").read_text(encoding="utf-8"))
        (SITE / "preview" / f"{key}.html").write_text(preview_page(key), encoding="utf-8")
        shutil.copy(b / "pattern.svg", SITE / "pattern" / f"{key}.svg")
        title = (b / "techpack.md").read_text(encoding="utf-8").splitlines()[0].replace("# Technikmappe – ", "")
        (SITE / "pattern" / f"{key}.html").write_text(pattern_page(key, label, title), encoding="utf-8")
        (SITE / "techpack" / f"{key}.html").write_text(techpack_page(key, label), encoding="utf-8")
        for view in ("three", "back"):
            src = b / f"render-{view}.webp"
            if src.exists():
                shutil.copy(src, SITE / "render" / f"{key}-{view}.webp")
        cards.append({"key": key, "label": label, "short": short, "desc": desc, "title": title,
                      "summary": summary, "manifest": manifest})

    from site_template import render_index  # local module next to this script
    (SITE / "index.html").write_text(render_index(cards), encoding="utf-8")
    thumb = ROOT / "viewer" / "thumb.png"
    if thumb.exists():
        shutil.copy(thumb, SITE / "thumb.png")
    import export_configurator  # geometry + page for the configurator
    sys.argv = [sys.argv[0], "--site", str(SITE)]
    export_configurator.main()
    for name in ("chelsea.html", "chelsea.js"):
        shutil.copy(ROOT / "viewer" / name, SITE / name)
    # Build the calibrated reference from its current spec on every site build.
    # The browser controls remain a separate geometric preview.
    subprocess.run(
        [
            sys.executable, str(ROOT / "tools" / "doll_top.py"),
            "--spec", str(ROOT / "specs" / "dolls" / "chelsea.yaml"),
            "--out", str(SITE / "pattern" / "chelsea-winter-top.svg"),
            "--pdf", str(SITE / "pattern" / "chelsea-winter-top.pdf"),
            "--summary", str(SITE / "pattern" / "chelsea-winter-top.json"),
        ],
        cwd=ROOT,
        check=True,
    )
    shutil.copy(ROOT / "viewer" / "vendor" / "LICENSE-three.txt", SITE / "vendor" / "LICENSE-three.txt")
    (SITE / ".nojekyll").touch()
    print(f"site -> {SITE}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    sys.exit(main())
