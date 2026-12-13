# Public repository and GitHub Pages

Date: 2026-12-13

The public repository is `uwarring82/bespoke-dress-workflow`. GitHub Pages uses
the repository's Actions workflow to publish `site/` over HTTPS. Public entry
points are the overview, `konfigurator.html` for the adult reference dresses,
and `chelsea.html` for the experimental doll top.

The publication combines the supplied original Git history with the subsequent
Chelsea and A4 work. The original four signed commits are preserved byte for
byte, archived on `archive/original-source`, and connected as ancestors of
`main`. See `history/README.md` for the bundle and verification details.

Two issues were corrected before initial deployment: the Pages build now
generates all four dress preview images using Playwright Chromium, and the
adult configurator uses ordinary browser downloads for its JPEG views and
selection JSON. The local build instructions include those image dependencies.

The existing 65 Python tests pass. The Pages workflow runs the test suite,
reference builds, Chromium image rendering and site assembly before deployment.
It also exercises both real WebGL configurators, size/colour selection, all six
adult detail images, and the three native JSON/JPEG downloads. This check uses
software WebGL in Chromium; the chat browser has WebGL disabled, where Chelsea's
2D fallback, controls and JSON download were verified separately.
The first WebGL check exposed a display defect: assigning `.hidden` on the SVG
fallback did not set its `hidden` attribute, so the fallback remained visible
after the 3D canvas loaded. Explicit attribute changes now control that handover
and restore the fallback if the graphics context is lost.
The separate history workflow checks the archived commit and ancestry without
write permission.

The Chelsea PDF is the fixed 139 mm reference draft documented in
`docs/chelsea.md`. Browser size controls change the schematic preview and JSON;
they do not regenerate the PDF or SVG. Physical fitting on the target doll and
fabric remains necessary. The adult configurator uses example size 38.

Prepared through ChatGPT at Ulrich Warring's request.
