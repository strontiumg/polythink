# Publishing a PolyThink release

PolyThink uses Git tags to trigger a verified GitHub Release.

## Before creating a release

1. Confirm `package-version.json`, `CHANGELOG.md`, and the README describe the version being released.
2. Ensure the repository has an explicit license if you intend to grant redistribution and derivative-work rights.
3. Check that the latest main-branch tests and security workflow pass.
4. Run the local checks:

```bash
python3 security_audit.py --git-history
python3 -m unittest discover -s tests -v
git diff --check
```

## Publish V14.0.0

After the release checklist is complete, from a local clone:

```bash
git checkout main
git pull --ff-only origin main

git tag -a v14.0.0 -m "PolyThink V14.0.0 — Universal Cross-Platform Edition"
git push origin v14.0.0
```

Pushing a tag matching `v*` triggers `.github/workflows/release.yml`. The workflow:

- checks out the tagged source and history;
- runs the security preflight;
- runs the offline tests;
- builds a source ZIP from the exact tagged commit;
- creates a GitHub Release with generated release notes and attaches the source ZIP.

The workflow fails closed: if preflight or tests fail, no release is published.

## Release updates

Never move or force-update a published release tag. Fix the issue in a new commit and publish a new patch version, for example `v14.0.1`.

## Manual fallback

If GitHub Actions is unavailable, create the release from GitHub's Releases page using the exact pushed tag. Attach the source archive generated from that tag and include the relevant CHANGELOG section.

## License requirement

A public repository is not automatically open source. Do not describe PolyThink as MIT-licensed, Apache-licensed, or otherwise permissively reusable until the matching `LICENSE` file has been approved and committed.
