# SITE CURRENT

- Status: local audiobook integration candidate; production upload blocked by media-hosting capacity decision.
- Branch: main
- Production baseline: c686f642b4a61e0096c9ebd8ba8dd224a7c8b366
- Rollback tag: SITE-PRE-SEO-SECURITY-V1
- Public URL: https://irenkipo.github.io/
- Visual state: LOCKED outside the explicitly approved audiobook placeholder replacement.
- Build: python tools/build/build-site.py
- QA: node tools/qa/qa-site.cjs and node tools/qa/security-scan.cjs
- Deployment source: generated dist artifact only.
- Audiobook: 11 verified local MP3 chapters and src/assets/audio/audio-manifest.json; MP3 files are ignored by Git.
- Hosting blocker: 519.1 MiB web audio must not be committed to the current GitHub Pages repository without an approved media-hosting decision.
- Production remains unchanged; no deployment has been attempted.
