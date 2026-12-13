"""Prevent missing publication assets and repository-relative site links."""
from __future__ import annotations

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import sys
from threading import Thread

import pytest


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_site
import check_publication


@pytest.fixture
def published(tmp_path, monkeypatch):
    monkeypatch.setattr(build_site, "SITE", tmp_path)
    for source, target in build_site.PUBLIC_PATHS.items():
        if source.endswith(".md"):
            continue
        destination = tmp_path / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / source, destination)
    # Surrounding site fixtures isolate Chelsea publication from expensive 3D
    # rendering, which the full browser/deployment workflow checks separately.
    (tmp_path / "index.html").write_text('<a href="chelsea.html">Chelsea</a>')
    (tmp_path / "konfigurator.html").write_text('<a href="index.html">Home</a>')
    (tmp_path / "chelsea.js").write_text("// Browser behavior tested separately.\n")
    (tmp_path / "vendor").mkdir()
    (tmp_path / "vendor/three.min.js").write_text("// Browser behavior tested separately.\n")
    build_site.publish_chelsea_documents()
    build_site.publication_manifest()
    return tmp_path


def test_actual_documents_publish_with_working_links_and_reviewed_assets(published):
    report = check_publication.check_site(published)
    assert report["reachable_publication_files"] == len(set(build_site.PUBLIC_PATHS.values()))
    assert report["physical_fit_validated"] is False
    document = (published / "docs/chelsea-photo-fit.html").read_text()
    assert 'href="../chelsea.html"' in document
    assert 'src="../render/chelsea-photo-knit-preview.png"' in document
    assert 'href="chelsea-sizing-sources.html"' in document


def test_missing_concept_image_blocks_publication(published):
    (published / "render/chelsea-photo-knit-preview.png").unlink()
    with pytest.raises(check_publication.PublicationError, match="Missing linked file"):
        check_publication.check_site(published)


def test_repository_relative_link_blocks_publication(published):
    page = published / "docs/chelsea-photo-fit.html"
    page.write_text(page.read_text().replace('href="../chelsea.html"', 'href="../viewer/chelsea.html"'))
    with pytest.raises(check_publication.PublicationError, match="Missing linked file"):
        check_publication.check_site(published)


def test_unconverted_markdown_and_missing_anchors_are_rejected(tmp_path):
    (tmp_path / "chelsea.html").write_text('<a href="guide.md">Guide</a>')
    (tmp_path / "guide.md").write_text("# Guide")
    with pytest.raises(check_publication.PublicationError, match="Unconverted Markdown"):
        check_publication.check_links(tmp_path, {"chelsea.html"})
    (tmp_path / "chelsea.html").write_text('<a href="#missing">Guide</a>')
    with pytest.raises(check_publication.PublicationError, match="Missing anchor"):
        check_publication.check_links(tmp_path, {"chelsea.html"})


def test_orphaned_publication_file_is_rejected(tmp_path):
    (tmp_path / "chelsea.html").write_text("Atelier")
    (tmp_path / "orphan.pdf").write_bytes(b"not linked")
    with pytest.raises(check_publication.PublicationError, match="Not reachable"):
        check_publication.check_links(tmp_path, {"chelsea.html", "orphan.pdf"})


def test_rewrite_preserves_queries_fragments_and_external_citations():
    assert build_site.public_link("chelsea-sizing-sources.md?view=full#manufacturer-evidence",
                                  "docs/chelsea-photo-fit.md", "docs/chelsea-photo-fit.html") == (
                                      "chelsea-sizing-sources.html?view=full#manufacturer-evidence")
    external = "https://service.mattel.com/us/productDetail.aspx?prodno=HJY17&siteid=27"
    assert build_site.public_link(external, "docs/chelsea-photo-fit.md", "docs/chelsea-photo-fit.html") == external
    assert check_publication.local_target("chelsea.html", external) is None
    with pytest.raises(ValueError, match="Unpublished local link"):
        build_site.public_link("../private/photo.jpeg", "docs/chelsea-photo-fit.md", "docs/chelsea-photo-fit.html")


def test_manifest_requires_exact_deployment_commit_and_file_inventory(published):
    manifest = json.loads((published / "publication.json").read_text())
    with pytest.raises(check_publication.PublicationError, match="Deployed commit"):
        check_publication.read_manifest(json.dumps(manifest).encode(), "0" * 40)
    manifest["files"].pop("render/chelsea-photo-knit-preview.png")
    with pytest.raises(check_publication.PublicationError, match="expected Chelsea files"):
        check_publication.read_manifest(json.dumps(manifest).encode())


def test_live_check_authenticates_served_bytes_and_rejects_stale_asset(published):
    class QuietHandler(SimpleHTTPRequestHandler):
        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(published)))
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        base = f"http://127.0.0.1:{server.server_port}/"
        commit = json.loads((published / "publication.json").read_text())["commit"]
        result = check_publication.check_live(base, commit)
        assert result["verified_live_files"] == len(set(build_site.PUBLIC_PATHS.values()))
        image = published / "render/chelsea-photo-knit-preview.png"
        image.write_bytes(image.read_bytes() + b"stale or changed asset")
        with pytest.raises(check_publication.PublicationError, match="Live SHA-256 mismatch"):
            check_publication.check_live(base, commit)
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)
