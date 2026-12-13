"""Command line: dresswork build | check | snapshot."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import measurements


def cmd_check(args) -> int:
    try:
        m = measurements.load(args.measurements)
    except measurements.MeasurementError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    print(f"✓ {m.label}: plausible")
    for k, v in m.as_dict().items():
        if k != "label":
            print(f"  {measurements.LABELS_DE[k]:<22} {v:6.1f} cm")
    return 0


def cmd_build(args) -> int:
    from .build import build
    res = build(args.design, args.measurements, args.out, args.fabric)
    s = res["summary"]
    print(f"build {res['build_id']} -> {res['out']}")
    for c in s["checks"]:
        print(f"  {'✓' if c['ok'] else '✗'} {c['name']}: {c['a']} / {c['b']}")
    print(f"  fabric ≈ {s['fabric_m']} m (estimate)")
    return 0 if res["checks_ok"] else 2


def cmd_snapshot(args) -> int:
    """Render preview.html to PNG with a headless Chromium (optional dependency)."""
    import asyncio
    try:
        from playwright.async_api import async_playwright
    except ImportError:
        print("playwright not installed: pip install -e .[snapshot] && playwright install chromium",
              file=sys.stderr)
        return 1

    async def run():
        async with async_playwright() as p:
            kw = {"args": ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]}
            if args.chrome:
                kw["executable_path"] = args.chrome
            browser = await p.chromium.launch(**kw)
            page = await browser.new_page(viewport={"width": args.width, "height": args.height})
            html = Path(args.preview).resolve()
            for view in args.views:
                await page.goto(f"file://{html}?view={view}")
                await page.wait_for_function("window.__ready === true", timeout=60000)
                await page.wait_for_timeout(800)
                out = html.with_name(f"preview-{view}.png")
                await page.screenshot(path=str(out))
                print(out)
            await browser.close()

    asyncio.run(run())
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="dresswork", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="validate a measurements file")
    c.add_argument("measurements")
    c.set_defaults(fn=cmd_check)

    b = sub.add_parser("build", help="pattern + preview + tech pack")
    b.add_argument("--design", required=True)
    b.add_argument("--measurements", required=True)
    b.add_argument("--fabric", help="override the design's fabric file")
    b.add_argument("--out", required=True)
    b.set_defaults(fn=cmd_build)

    s = sub.add_parser("snapshot", help="PNG views of a preview.html (needs playwright)")
    s.add_argument("preview")
    s.add_argument("--views", nargs="+", default=["front", "three", "back"])
    s.add_argument("--width", type=int, default=1200)
    s.add_argument("--height", type=int, default=900)
    s.add_argument("--chrome", help="path to a Chrome/Chromium executable")
    s.set_defaults(fn=cmd_snapshot)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
