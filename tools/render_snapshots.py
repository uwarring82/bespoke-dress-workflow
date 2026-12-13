"""Clean WebP renders of each build's preview (for the project site).

    python tools/render_snapshots.py [--chrome /path/to/chrome]

Install the snapshot extra and Playwright Chromium first. Writes
build/<design>/render-{three,back}.webp for build_site.py to publish.
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DESIGNS = ["new-look", "etui"]
VIEWS = ["three", "back"]


async def shoot(chrome: str | None) -> None:
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        kw = {"headless": True,
              "args": ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"]}
        if chrome:
            kw["executable_path"] = chrome
        browser = await p.chromium.launch(**kw)
        page = await browser.new_page(viewport={"width": 700, "height": 1150}, device_scale_factor=1.5)
        for d in DESIGNS:
            html = ROOT / "build" / d / "preview.html"
            for v in VIEWS:
                await page.goto(f"{html.as_uri()}?clean&view={v}&bg=ffffff")
                await page.wait_for_function("window.__ready === true", timeout=60000)
                await page.wait_for_timeout(800)
                png = html.with_name(f"render-{v}.png")
                await page.screenshot(path=str(png))
                im = Image.open(png).convert("RGB")
                bounds = ImageOps.invert(im).getbbox()
                if bounds is None:
                    raise RuntimeError(f"blank snapshot for {d}/{v}; check software WebGL")
                x0, y0, x1, y1 = bounds
                pad = 30
                im = im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))
                im.save(png.with_suffix(".webp"), quality=86)
                png.unlink()
                print(png.with_suffix(".webp"))
        await browser.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--chrome")
    asyncio.run(shoot(ap.parse_args().chrome))
