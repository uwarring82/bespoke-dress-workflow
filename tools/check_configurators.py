"""Smoke-test the built site's real WebGL views and native file downloads.

Run after build_site.py, with the snapshot extra and Playwright Chromium
installed. An ephemeral localhost server serves site/; no external app host,
mock WebGL, screenshot comparison, or altered rendering settings are used.
Downloads and failure diagnostics go to build/browser-checks/.
"""
from __future__ import annotations

import argparse
import asyncio
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import urlparse

from PIL import Image
from playwright.async_api import async_playwright, expect


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build" / "browser-checks"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, _format, *_args):
        pass


@contextmanager
def serve(site):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(site))) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": .1}, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join(timeout=2)


def watch_errors(page, base, errors):
    page.on("pageerror", lambda error: errors.append(f"JavaScript: {error}"))
    # Optional Google Fonts and the absent favicon are not application errors.
    # Local failed resources are checked separately, including model JSON.
    page.on("console", lambda message: errors.append(f"Console: {message.text}")
            if message.type == "error" and not message.text.startswith("Failed to load resource:") else None)

    def local_resource(url):
        return url.startswith(base) and urlparse(url).path != "/favicon.ico"

    page.on("response", lambda response: errors.append(f"HTTP {response.status}: {response.url}")
            if response.status >= 400 and local_resource(response.url) else None)
    page.on("requestfailed", lambda request: errors.append(f"Request failed: {request.url}: {request.failure}")
            if local_resource(request.url) else None)


async def require_webgl(page, selector):
    canvas = page.locator(selector)
    await expect(canvas).to_be_visible()
    result = await canvas.evaluate("""canvas => {
      const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
      if (!gl || gl.isContextLost() || !canvas.width || !canvas.height) return null;
      const debug = gl.getExtension('WEBGL_debug_renderer_info');
      return debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
    }""")
    assert result, f"No live WebGL context on {selector}"
    print(f"  WebGL renderer: {result}", flush=True)


async def download(page, selector, filename):
    async with page.expect_download(timeout=30000) as pending:
        await page.locator(selector).click()
    item = await pending.value
    assert item.suggested_filename == filename, item.suggested_filename
    destination = OUTPUT / filename
    await asyncio.wait_for(item.save_as(destination), timeout=30)
    assert destination.stat().st_size > 0, f"Empty download: {filename}"
    return destination


async def chelsea(page, base):
    await page.goto(base + "chelsea.html", wait_until="domcontentloaded")
    await expect(page.locator("#status")).to_contain_text("3D-Formstudie", timeout=60000)
    await expect(page.locator("#fallback")).to_be_hidden()
    await require_webgl(page, "#view canvas")
    await page.locator("#preset").select_option("135")
    await page.get_by_role("button", name="Salbei", exact=True).click()
    await expect(page.locator("#height")).to_have_value("135")
    await expect(page.locator("#color")).to_have_value("#a6b69b")
    await page.locator("#back").click()
    await expect(page.locator("#status")).to_contain_text("3D-Formstudie")
    saved = await download(page, "#save", "chelsea-design.json")
    record = json.loads(saved.read_text())
    assert record["schema"] == "dresswork/chelsea-preview/v1", record
    assert {key: record[key] for key in ("height_mm", "chest_mm", "arm_mm", "color")} == {
        "height_mm": 135, "chest_mm": 66, "arm_mm": 35, "color": "#a6b69b"
    }, record
    print("  Preset, colour, back view, and downloaded JSON passed.", flush=True)


async def adult(page, base):
    await page.goto(base + "konfigurator.html", wait_until="domcontentloaded")
    await page.wait_for_function("() => window.__konfig?.ready()", timeout=60000)
    await expect(page.locator("#loading")).to_be_hidden()
    await require_webgl(page, "#cv")
    await page.locator('#presets button[data-h="#1f2a44"]').click()
    await expect(page.locator("#hex")).to_have_value("#1f2a44")
    await page.wait_for_function("() => window.__konfig.S.kleid === '#1f2a44'")
    print("  Adult model and colour control passed; rendering six detail views...", flush=True)
    await page.locator("#final").click()
    await expect(page.locator("#strip figure")).to_have_count(6, timeout=180000)
    await page.wait_for_function("""() => {
      const images = [...document.querySelectorAll('#strip img')];
      return images.length === 6 && images.every(image => image.complete && image.naturalWidth > 0);
    }""")
    await expect(page.locator("#final")).to_be_enabled()
    await expect(page.locator("#dstatus")).to_contain_text("bereit zum Herunterladen")
    saved = await download(page, "#savejson", "auswahl-new-look.json")
    record = json.loads(saved.read_text())
    assert record["schema"] == "dresswork/selection/v1", record
    assert record["auswahl"]["design"] == "new-look", record
    assert record["auswahl"]["kleid"] == "#1f2a44", record
    picture = await download(page, "#saveimg", "kleid-new-look-gesamtansicht.jpg")
    with Image.open(picture) as image:
        assert image.format == "JPEG", image.format
        assert min(image.size) >= 200, image.size
        image.load()
        # Reject an empty/solid render without relying on fragile reference pixels.
        extrema = image.convert("RGB").resize((64, 64)).getextrema()
        assert max(high - low for low, high in extrema) > 10, "Downloaded render is uniform"
        print(f"  Six views, selected-colour JSON, and decoded JPEG {image.size} passed.", flush=True)


async def check(base):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(headless=True, args=[
            "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"
        ])
        context = await browser.new_context(viewport={"width": 1100, "height": 800},
                                            device_scale_factor=1, accept_downloads=True)
        context.set_default_timeout(30000)
        try:
            # Close each view before opening the next, keeping software GPU load modest.
            for name, scenario in [("chelsea", chelsea), ("adult", adult)]:
                print(f"Checking {name} configurator...", flush=True)
                page = await context.new_page()
                errors = []
                watch_errors(page, base, errors)
                try:
                    await scenario(page, base)
                    assert not errors, "\n".join(errors)
                except Exception:
                    (OUTPUT / f"{name}-errors.txt").write_text("\n".join(errors), encoding="utf-8")
                    try:
                        await page.screenshot(path=OUTPUT / f"{name}-failure.png", timeout=10000)
                    except Exception as capture_error:
                        print(f"Diagnostic screenshot unavailable: {capture_error}", flush=True)
                    raise
                finally:
                    await page.close()
        finally:
            await context.close()
            await browser.close()
    print("Both real WebGL configurators and all three native downloads passed.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=ROOT / "site")
    args = parser.parse_args()
    site = args.site.resolve()
    if not all((site / name).is_file() for name in ("chelsea.html", "konfigurator.html")):
        parser.error("built configurators are missing; run tools/build_site.py first")
    with serve(site) as base:
        asyncio.run(check(base))


if __name__ == "__main__":
    main()
