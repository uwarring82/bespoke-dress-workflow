"""Check generated publication links and optionally the deployed Pages bytes.

Run after build_site.py. External source citations are retained but are not
fetched. --base-url fetches only publication.json and its listed public files;
each response must match the SHA-256 recorded by the build.
"""
from __future__ import annotations

import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import posixpath
import re
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler

from build_site import CHELSEA_ASSETS, PUBLIC_PATHS, ROOT


PUBLIC_BASE = "https://uwarring82.github.io/bespoke-dress-workflow/"


class PublicationError(ValueError):
    """The generated or served files do not meet the publication contract."""


class Document(HTMLParser):
    def __init__(self, content: str):
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self.anchors: set[str] = set()
        self.feed(content)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        self.links.extend(value for name, value in attrs
                          if name in ("href", "src") and value is not None)
        if attributes.get("id"):
            self.anchors.add(attributes["id"])
        if tag == "a" and attributes.get("name"):
            self.anchors.add(attributes["name"])


def local_target(source: str, link: str, base_url: str = PUBLIC_BASE):
    """Return a site-relative path and fragment, or None for external links."""
    parsed = urlsplit(link)
    base = urlsplit(base_url)
    path = unquote(parsed.path)
    if parsed.scheme or parsed.netloc:
        if parsed.scheme not in ("", "http", "https") or parsed.netloc != base.netloc:
            return None
        if not path.startswith(base.path):
            raise PublicationError(f"Link leaves the project site: {source}: {link}")
        path = path[len(base.path):]
    elif path.startswith("/"):
        if not path.startswith(base.path):
            raise PublicationError(f"Root-relative link leaves the project site: {source}: {link}")
        path = path[len(base.path):]
    else:
        path = posixpath.join(posixpath.dirname(source), path) if path else source
    path = posixpath.normpath(path)
    if path == ".." or path.startswith("../") or path.startswith("/"):
        raise PublicationError(f"Link escapes the generated site: {source}: {link}")
    if path == ".":
        path = "index.html"
    if path.endswith(".md"):
        raise PublicationError(f"Unconverted Markdown link: {source}: {link}")
    return path, unquote(parsed.fragment)


def check_links(site: Path, expected_paths=None, base_url: str = PUBLIC_BASE):
    """Check links in every HTML file and reachability from the atelier."""
    expected = set(PUBLIC_PATHS.values() if expected_paths is None else expected_paths)
    documents = {path.relative_to(site).as_posix(): Document(path.read_text(encoding="utf-8"))
                 for path in site.rglob("*.html")}
    graph: dict[str, set[str]] = {}
    checked = 0
    for source, document in documents.items():
        graph[source] = set()
        for link in document.links:
            target = local_target(source, link, base_url)
            if target is None:
                continue
            path, anchor = target
            candidate = site / path
            if candidate.is_dir():
                path = posixpath.join(path, "index.html")
                candidate = site / path
            if not candidate.is_file():
                raise PublicationError(f"Missing linked file: {source}: {link} -> {path}")
            if anchor and path in documents and anchor not in documents[path].anchors:
                raise PublicationError(f"Missing anchor: {source}: {link}")
            graph[source].add(path)
            checked += 1
    seen, pending = set(), ["chelsea.html"]
    while pending:
        path = pending.pop()
        if path not in seen:
            seen.add(path)
            pending.extend(graph.get(path, ()))
    missing = expected - seen
    if missing:
        raise PublicationError(f"Not reachable from Chelsea atelier: {sorted(missing)}")
    return {"html_pages": len(documents), "local_links": checked,
            "reachable_publication_files": len(expected)}


def read_manifest(data: bytes, expected_commit: str | None = None):
    manifest = json.loads(data)
    if manifest.get("schema") != "dresswork/publication/v1":
        raise PublicationError("Unsupported publication manifest schema")
    if not re.fullmatch(r"[0-9a-f]{40}", manifest.get("commit", "")):
        raise PublicationError("Publication manifest has no valid commit SHA")
    if expected_commit and manifest["commit"] != expected_commit:
        raise PublicationError(f"Deployed commit {manifest['commit']} != expected {expected_commit}")
    files = manifest.get("files", {})
    if set(files) != set(PUBLIC_PATHS.values()):
        raise PublicationError("Publication manifest does not contain exactly the expected Chelsea files")
    if any(not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value)
           for value in files.values()):
        raise PublicationError("Publication manifest contains an invalid SHA-256")
    return manifest


def check_site(site: Path):
    report = check_links(site)
    manifest = read_manifest((site / "publication.json").read_bytes())
    for path, digest in manifest["files"].items():
        if hashlib.sha256((site / path).read_bytes()).hexdigest() != digest:
            raise PublicationError(f"Publication manifest hash mismatch: {path}")
    for source, target in CHELSEA_ASSETS.items():
        if (site / target).read_bytes() != (ROOT / source).read_bytes():
            raise PublicationError(f"Published asset differs from reviewed source: {target}")
    review_path = PUBLIC_PATHS["specs/dolls/chelsea-photo-review-2026-12-13.json"]
    review = json.loads((site / review_path).read_text(encoding="utf-8"))
    if review.get("physical_fit_validated") is not False:
        raise PublicationError("Physical fit must remain explicitly unverified")
    measurements = review.get("required_measurements", [])
    if len(measurements) != 10 or any(item.get("value_mm", "missing") is not None for item in measurements):
        raise PublicationError("The ten deferred direct measurements must remain null")
    return {**report, "commit": manifest["commit"], "manifest_hashes": len(manifest["files"]),
            "reviewed_assets": len(CHELSEA_ASSETS), "physical_fit_validated": False}


class SameSiteRedirects(HTTPRedirectHandler):
    def __init__(self, base_url: str):
        super().__init__()
        self.base = urlsplit(base_url)

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        destination = urlsplit(newurl)
        if (destination.scheme, destination.netloc) != (self.base.scheme, self.base.netloc) or not destination.path.startswith(self.base.path):
            raise PublicationError(f"Redirect leaves supplied public site: {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_live(base_url: str, expected_commit: str | None = None):
    base_url = base_url.rstrip("/") + "/"
    parsed = urlsplit(base_url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.query or parsed.fragment:
        raise PublicationError("Supply an HTTP(S) public site base URL without query or fragment")
    opener = build_opener(SameSiteRedirects(base_url))

    def get(path):
        url = urljoin(base_url, path)
        request = Request(url, headers={"User-Agent": "dresswork-publication-check/1", "Cache-Control": "no-cache"})
        with opener.open(request, timeout=20) as response:
            if response.status != 200:
                raise PublicationError(f"Unexpected HTTP {response.status}: {url}")
            return response.read()

    manifest = read_manifest(get("publication.json"), expected_commit)
    print(f"HTTP 200 publication.json: commit {manifest['commit']}", flush=True)
    for path, digest in manifest["files"].items():
        data = get(path)
        if hashlib.sha256(data).hexdigest() != digest:
            raise PublicationError(f"Live SHA-256 mismatch: {path}")
        print(f"HTTP 200 {path}: SHA-256 matches ({len(data)} bytes)", flush=True)
    return {"base_url": base_url, "commit": manifest["commit"],
            "verified_live_files": len(manifest["files"])}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=ROOT / "site")
    parser.add_argument("--base-url", help="Also verify the deployed publication manifest and file bytes")
    parser.add_argument("--expected-commit", help="Require this exact deployed commit SHA")
    args = parser.parse_args(argv)
    if args.expected_commit and not args.base_url:
        parser.error("--expected-commit requires --base-url")
    print(json.dumps({"local": check_site(args.site)}, indent=2), flush=True)
    if args.base_url:
        print(json.dumps({"live": check_live(args.base_url, args.expected_commit)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
