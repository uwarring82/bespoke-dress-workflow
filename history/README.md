# Original source history

The supplied original ZIP contains four SSH-signed commits attributed to
Claude. This complete Git bundle retains their exact bytes, authors, dates,
parents, trees and signatures. The original source has no tracked personal
measurement files.

- Original head: `9e266e50c6a1d656c8ea4d501e73bd71a7f2674a`
- Original branch: `main`
- Reachable commits: 4
- Bundle SHA-256: `0969351302a9479353ab01029b0c116ee66f5bfbcff7a5accf6ff538a84d255d`

```bash
git bundle verify history/original-source.bundle
git clone history/original-source.bundle original-checkout
```

The original head is published on `archive/original-source`. The integration
commit retains that original head as a second parent while keeping the current
published source tree. The `Verify original source history` workflow checks
the bundle, archive branch and ancestry with read-only repository permission.

During initial publication, the Actions token could receive the original Git
objects but was not permitted to create a branch containing historical workflow
files. The connected GitHub app, which had the required workflow permissions,
created the archive branch and integration commit. No permissions were expanded
and no signed source commit was rewritten.
