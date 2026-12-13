"""Index page of the project site (German). Called by build_site.py."""

from __future__ import annotations

import html
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _de(v: float, digits: int = 1) -> str:
    return f"{v:.{digits}f}".replace(".", ",")


def _facts(card: dict) -> dict:
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from dresswork import spec
    from dresswork.techpack import NECKLINE_DE
    d = spec.load_design(ROOT / "specs" / "designs" / f"{card['key']}.yaml")
    s = card["summary"]
    skirt = {"circle": "Tellerrock", "gathered": "gekräuselt", "pencil": "Bleistiftrock"}[d.skirt.style]
    if d.skirt.style == "circle":
        skirt += " über Petticoat" if d.skirt.petticoat else ""
    return {
        "Rock": skirt,
        "Länge ab Taille": f"{_de(d.skirt.length, 0)} cm",
        "Ausschnitt": f"{NECKLINE_DE[d.bodice.neckline.style]}, vorne {_de(d.bodice.neckline.front_depth)} cm tief",
        "Zugaben Brust · Taille · Hüfte": f"{_de(d.bodice.ease_bust, 0)} · {_de(d.bodice.ease_waist, 0)} · {_de(d.skirt.ease_hip, 0)} cm",
        "Stoff": f"{d.fabric.name}, {d.fabric.weight_gsm:g} g/m²",
        "Stoffverbrauch (Schätzung)": f"{_de(s['fabric_m'])} m bei {d.fabric.width_cm:g} cm",
        "Saumdurchmesser in der Vorschau": (f"{_de(2 * s['model']['hem_radius_cm'], 0)} cm"
                                            if d.skirt.style != "pencil" else "körpernah, verjüngt"),
        "Nahtprüfungen": f"{sum(c['ok'] for c in s['checks'])} von {len(s['checks'])} bestanden",
        "_color": d.fabric.color,
    }


def render_index(cards: list[dict]) -> str:
    facts = [_facts(c) for c in cards]
    e = html.escape

    model_cards = []
    for c, f in zip(cards, facts):
        k = c["key"]
        model_cards.append(f"""
    <article class="env">
      <header><span class="tag">{e(c['label'])}</span><span class="sw" style="background:{f['_color']}"></span></header>
      <div class="pic" data-key="{k}">
        <img src="render/{k}-three.webp" alt="3D-Vorschau {e(c['short'])}, Ansicht schräg vorne">
      </div>
      <div class="flip" role="group" aria-label="Ansicht {e(c['short'])}">
        <button aria-pressed="true" data-key="{k}" data-v="three">Vorne</button>
        <button aria-pressed="false" data-key="{k}" data-v="back">Hinten</button>
      </div>
      <h3>{e(c['short'])}</h3>
      <p>{e(c['desc'])}</p>
      <nav class="go">
        <a class="pri" href="preview/{k}.html">3D-Vorschau</a>
        <a href="pattern/{k}.html">Schnittbogen</a>
        <a href="techpack/{k}.html">Technikmappe</a>
      </nav>
    </article>""")

    rows = []
    for name in [n for n in facts[0] if not n.startswith("_")]:
        rows.append(f"<tr><td>{e(name)}</td>" + "".join(f"<td>{e(f[name])}</td>" for f in facts) + "</tr>")

    checks = []
    for c in cards:
        items = "".join(
            f"<li><span class='ok'>{'✓' if ch['ok'] else '✗'}</span><span>{e(ch['name'])}</span>"
            f"<span class='num'>{_de(ch['a'])} / {_de(ch['b'])}</span></li>"
            for ch in c["summary"]["checks"])
        checks.append(f"<div><h3>{e(c['label'])} · {e(c['short'])}</h3><ul class='chk'>{items}</ul></div>")

    m0 = cards[0]["manifest"]
    builds = " · ".join(f"{e(c['short'])} <code>{e(c['manifest']['build_id'])}</code>" for c in cards)

    return f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Maßkleid – Arbeitsablauf</title>
<link rel="artifact-thumbnail" href="thumb.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Libre+Bodoni:ital,wght@0,500;0,700;1,500&family=Figtree:wght@400;600;700&family=IBM+Plex+Mono&display=swap" rel="stylesheet">
<style>
/* VOICE: calm, exact, a little festive — a gift, built like a lab project.
   IDEA: a 1950s sewing-pattern envelope: two models, a piece list, a stitched seam line.
   PICTURE: the two 3D renders as envelope illustrations, flippable front/back.
   COLOUR and TYPE: white paper, navy band, sateen-red accent (the fabrics' own colours); Libre Bodoni + Figtree.
   LAYOUT: envelope pair first, then the seam-line workflow on navy, comparison, checks, status. */
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#12151d);--ink:light-dark(#1b1e27,#eceae4);
--mute:light-dark(#5d6170,#a3a6b2);--navy:light-dark(#1f2a44,#c9d3ea);--band:light-dark(#1f2a44,#0b0e15);
--red:light-dark(#a3272f,#e2626a);--line:light-dark(#dfdbd2,#2b3040);--card:light-dark(#ffffff,#1a1e29)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Figtree,system-ui,sans-serif;overflow-x:clip}}
h1,h2,h3{{font-family:"Libre Bodoni",Georgia,serif;line-height:1.08;margin:0;color:var(--navy)}}
a{{color:var(--red)}} code{{font-family:"IBM Plex Mono",ui-monospace,monospace;font-size:.88em;overflow-wrap:anywhere}}
.band{{padding:clamp(28px,4vw,64px) max(5vw,16px)}} .wrap{{max-width:1240px;margin:0 auto}}
html{{scroll-padding-top:72px}}
@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition:none!important}}}}
</style></head>
<body>

<style>
.bar{{display:flex;flex-wrap:wrap;gap:6px 20px;align-items:baseline;padding:14px max(5vw,16px);border-bottom:1px solid var(--line)}}
.bar b{{font-family:"Libre Bodoni",serif;font-size:20px;color:var(--navy);margin-right:auto}}
.bar a{{text-decoration:none;color:var(--ink);font-size:14px;padding:6px 0}}
.hero h1{{font-size:clamp(32px,5vw,52px);text-wrap:balance;max-width:24ch}}
.lede{{font-size:17px;max-width:62ch;color:var(--mute);margin:14px 0 0}}
.envs{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(16px,3vw,36px);margin-top:clamp(24px,3vw,40px)}}
.env{{background:var(--card);border:1.5px solid var(--navy);border-radius:4px;padding:18px;display:flex;flex-direction:column;box-shadow:6px 6px 0 light-dark(#efe9df,#0b0e15)}}
.env header{{display:flex;justify-content:space-between;align-items:center;border-bottom:1px dashed var(--line);padding-bottom:10px}}
.tag{{font-weight:700;color:var(--red);font-size:14px}}
.sw{{width:22px;height:22px;border-radius:50%;border:1px solid var(--line)}}
.pic{{background:#fff;border-radius:3px;margin:14px 0 8px;aspect-ratio:4/4.4;overflow:hidden}}
.pic img{{width:100%;height:100%;object-fit:contain;display:block;transition:opacity .25s}}
.flip{{display:flex;gap:6px;justify-content:center;margin-bottom:10px}}
.flip button,.go a{{font:600 14px Figtree,sans-serif;min-height:44px;padding:10px 14px;border-radius:6px;border:1.5px solid var(--navy);background:transparent;color:var(--navy);cursor:pointer;text-decoration:none;display:inline-flex;align-items:center}}
.flip button[aria-pressed=true]{{background:var(--navy);color:var(--bg)}}
.env h3{{font-size:28px}} .env p{{margin:6px 0 14px;color:var(--mute)}}
.go{{display:flex;flex-wrap:wrap;gap:8px;margin-top:auto}}
.go a.pri{{background:var(--red);border-color:var(--red);color:#fff}}
:focus-visible{{outline:3px solid var(--red);outline-offset:2px}}
.sample{{font-size:13px;color:var(--mute);margin-top:14px}}
.cta{{display:inline-flex;align-items:center;min-height:48px;margin-top:20px;padding:12px 20px;border-radius:8px;background:var(--red);color:#fff;font-weight:700;text-decoration:none}}
@media(max-width:700px){{.envs{{grid-template-columns:minmax(0,1fr)}}}}
</style>
<div class="bar"><b>dresswork</b><a href="konfigurator.html"><strong>Konfigurator</strong></a><a href="#modelle">Modelle</a><a href="#ablauf">Ablauf</a><a href="#vergleich">Vergleich</a><a href="#pruefungen">Prüfungen</a><a href="#stand">Stand</a></div>
<section class="band hero" id="modelle"><div class="wrap">
  <h1>Ein Kleid, reproduzierbar gebaut</h1>
  <p class="lede">Von Körpermaßen über einen parametrischen Schnitt zur 3D-Vorschau und zur Übergabemappe für das Atelier. Jede Anprobe fließt als Korrektur in die Vorgaben zurück, sodass sich das fertige Kleid aus dem Repository neu erzeugen lässt.</p>
  <a class="cta" href="konfigurator.html">Farben, Zubehör und Monogramm wählen →</a>
  <a class="cta" href="chelsea.html">Chelsea Winteratelier: Farben und Größen →</a>
  <div class="envs">{''.join(model_cards)}
  </div>
  <p class="sample">Gezeigt mit Beispielmaßen (etwa Damengröße 38), nicht mit echten Körpermaßen.</p>
</div></section>

<style>
.flow{{background:var(--band);color:#eef1f8}}
.flow h2{{color:#fff;font-size:clamp(28px,3.5vw,40px)}}
.flow p.k{{color:#c3cbe0;max-width:62ch}}
.seam{{list-style:none;padding:0;margin:32px 0 0;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:0;position:relative}}
.seam::before{{content:"";position:absolute;left:0;right:0;top:17px;border-top:2px dashed #e2626a}}
.seam li{{position:relative;padding:44px 12px 0 0}}
.seam li::before{{content:"";position:absolute;top:8px;left:0;width:20px;height:20px;border-radius:50%;background:#1f2a44;border:2px solid #e2626a}}
.seam b{{display:block;color:#fff;font-size:16px}} .seam span{{color:#c3cbe0;font-size:14px}}
.loop{{margin-top:22px;color:#f0b4b8;font-size:14px}}
@media(max-width:900px){{.seam{{grid-template-columns:minmax(0,1fr)}}.seam::before{{left:10px;right:auto;top:0;bottom:0;border-top:0;border-left:2px dashed #e2626a}}
.seam li{{padding:0 0 22px 40px}}.seam li::before{{top:2px}}}}
</style>
<section class="band flow" id="ablauf"><div class="wrap">
  <h2>Der Ablauf, eine Naht entlang</h2>
  <p class="k">Jede Station hat eine Eingabe, ein Ergebnis im Repository und eine Prüfung, bevor es weitergeht.</p>
  <ol class="seam">
    <li><b>Maße</b><span>direkt gemessen oder aus einem passenden Kleidungsstück geschätzt</span></li>
    <li><b>Entwurf und Stoff</b><span>Silhouette, Ausschnitt, Rock, Zugaben, Stoffdaten als YAML</span></li>
    <li><b>Schnitt</b><span>Oberteil mit Abnähern, Rock passend zur Taillennaht, automatische Nahtprüfungen</span></li>
    <li><b>3D-Vorschau</b><span>Büste aus den Maßen, Faltenwurf aus Stoffsteifigkeit und Rockweite</span></li>
    <li><b>Atelier</b><span>Technikmappe, Schnittbogen 1:1 und Vorschau als gemeinsame Grundlage</span></li>
    <li><b>Anproben</b><span>Nessel-Probeteil, dann Oberstoff; Korrekturen werden protokolliert</span></li>
  </ol>
  <p class="loop">↺ Korrekturen aus den Anproben gehen als Anpassungen zurück in die Maße und den Entwurf, dann wird neu gebaut.</p>
</div></section>

<style>
.cmp h2,.chks h2,.st h2{{font-size:clamp(28px,3.5vw,40px)}}
table{{border-collapse:collapse;width:100%;margin-top:20px;font-size:15px}}
th,td{{border-bottom:1px solid var(--line);padding:10px 10px;text-align:left;vertical-align:top}}
th{{font-family:"Libre Bodoni",serif;font-size:19px;color:var(--navy)}}
td:first-child{{color:var(--mute);width:30%}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px}}.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:8em;text-align:start;width:auto}}.stack td::before{{content:attr(data-l);float:inline-start;width:7.5em;margin-inline-start:-8em;white-space:normal;color:var(--mute)}}.stack td:first-child{{padding-inline-start:0;font-weight:600;color:var(--ink)}}.stack td:first-child::before{{content:none}}}}
</style>
<section class="band cmp" id="vergleich"><div class="wrap">
  <h2>Zwei Silhouetten, ein Oberteil</h2>
  <table class="stack"><thead><tr><th></th>{''.join(f"<th>{e(c['label'])} · {e(c['short'])}</th>" for c in cards)}</tr></thead>
  <tbody>{''.join(rows)}</tbody></table>
</div></section>

<style>
.chks .grid{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(16px,3vw,40px);margin-top:20px}}
.chks h3{{font-size:21px;margin-bottom:8px}}
.chk{{list-style:none;padding:0;margin:0}}
.chk li{{display:grid;grid-template-columns:1.6em minmax(0,1fr) auto;gap:8px;padding:8px 0;border-bottom:1px solid var(--line);font-size:15px}}
.ok{{color:var(--red);font-weight:700}} .num{{font-variant-numeric:tabular-nums;white-space:nowrap;color:var(--mute)}}
@media(max-width:700px){{.chks .grid{{grid-template-columns:minmax(0,1fr)}}}}
</style>
<section class="band chks" id="pruefungen"><div class="wrap">
  <h2>Was automatisch geprüft wird</h2>
  <p class="lede">Gegenüberliegende Nähte müssen nach dem Schließen der Abnäher gleich lang sein, die Taillennaht von Rock und Oberteil muss aufgehen. Werte in cm.</p>
  <div class="grid">{''.join(checks)}</div>
</div></section>

<style>
.st .cols{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:clamp(16px,3vw,40px);margin-top:20px}}
.st h3{{font-size:21px;margin-bottom:6px}} .st ul{{margin:0;padding-left:1.1em}} .st li{{margin:6px 0}}
.foot{{border-top:1px solid var(--line);color:var(--mute);font-size:13px}}
@media(max-width:700px){{.st .cols{{grid-template-columns:minmax(0,1fr)}}}}
</style>
<section class="band st" id="stand"><div class="wrap">
  <h2>Stand und Grenzen</h2>
  <div class="cols">
    <div><h3>Geprüft</h3><ul>
      <li>22 automatische Tests: geschlossene Schnittteile, gleich lange Abnäherschenkel, passende Nähte, korrekte Nahtzugabe</li>
      <li>Die 3D-Büste trifft Brust-, Taillen- und Hüftumfang auf 0,3 cm</li>
      <li>Zwei Builds desselben Stands erzeugen identische Dateien</li>
    </ul></div>
    <div><h3>Noch offen</h3><ul>
      <li>Der Schnitt ist eine vereinfachte, offen dokumentierte Grundkonstruktion, noch nicht an einem Probeteil geprüft</li>
      <li>Der Faltenwurf ist ein Modell, keine Stoffsimulation; die Blender-Stufe ist vorbereitet, aber noch nicht gelaufen</li>
      <li>Der Stoffverbrauch ist eine Schätzung; das Lagebild macht das Atelier</li>
    </ul></div>
  </div>
</div></section>
<footer class="band foot"><div class="wrap">
  dresswork {e(m0['dresswork_version'])} · Commit <code>{e(str(m0.get('git_commit')))}</code> · {builds} · Privates Projekt; diese Seite zeigt ausschließlich Beispielmaße.
</div></footer>

<script>
{{
  for (const b of document.querySelectorAll(".flip button")) {{
    b.addEventListener("click", () => {{
      const k = b.dataset.key;
      for (const o of document.querySelectorAll(`.flip button[data-key="${{k}}"]`)) o.setAttribute("aria-pressed", o === b);
      const img = document.querySelector(`.pic[data-key="${{k}}"] img`);
      img.style.opacity = 0;
      setTimeout(() => {{ img.src = `render/${{k}}-${{b.dataset.v}}.webp`; img.style.opacity = 1; }}, 150);
    }});
  }}
  const label = () => {{
    for (const c of document.querySelectorAll(".stack td:not([data-l])")) {{
      let i = 0, p = c; while ((p = p.previousElementSibling)) i += p.colSpan;
      c.dataset.l = c.closest("table").rows[0].cells[i]?.textContent || "";
    }}
  }};
  label();
  const mo = new MutationObserver(label);
  mo.observe(document.body, {{ childList: true, subtree: true }});
}}
</script>
</body></html>
"""
