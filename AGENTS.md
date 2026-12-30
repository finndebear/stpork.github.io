# Working on the MDVu website

This checkout builds the English and Russian site. Start at the repository root with `git status --short --branch`. The site builds from the committed data with Python 3 and Node.js. The [application](https://github.com/stpork/mdvu) is a separate repository. A sibling checkout is only needed when deliberately syncing application evidence.

## Trace a discrepancy before changing data

- A stale installer starts in `mdvu/data/release.json`. Check the versioned URL, byte length, digest and matching stable alias in `scripts/update-release.py`. A release refresh calls GitHub and writes the manifest. Ordinary page work uses the committed file.
- A wrong benchmark starts with the selector in `mdvu/data/comparison.json`. The landing row, performance study and gallery can refer to three different builds. Changing the download version must not relabel old measurements. Keep missing observations, platform labels and sample counts explicit.
- A mismatched diagram starts with the gallery manifest, the exported SVG and the downloadable fixture. Compare the fixture against its CI revision before using `scripts/sync-app-docs.py`. Do not replace the historical 73-case input with the current catalogue.

## Edit and verify

- Edit templates and translated copy in `scripts/build.py`, styles in `mdvu/assets/site.css`, and interactions in `mdvu/assets/site.js` and `theme.js`. Keep both languages, themes, links and keyboard controls working.
- Regenerate the six MDVu pages, 404 page and redirects with the builder. Review and commit changed generated files with their sources. Rebuild once more to check determinism.
- Keep historical comparison inputs separate from current gallery data. Follow the [synchronization procedure](README.md#comparison-evidence-and-synchronization) for updates.

```sh
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/build.py
python3 scripts/check.py
node --check mdvu/assets/site.js
node --check mdvu/assets/theme.js
node scripts/check-theme.cjs
git diff --check
```

For UI changes serve the **repository root** with `python3 -m http.server 8765 --bind 127.0.0.1`. Open `/mdvu/` and `/mdvu/ru/`. Run the [Playwright checks](README.md#browser-checks) for gallery changes. Verify mobile and desktop layouts, Markdown copy and fallback, and labels in previews and standalone SVGs. Keep screenshots, reports and Playwright dependencies in ignored `.qa/`.

## Integration

Target `develop` for routine changes. Before merging, verify that [Pages CI](.github/workflows/pages.yml) passed on the current PR head. One completed CodeRabbit review of the current changes is enough. If CodeRabbit is unavailable in CI, run it locally. If the local CLI is unavailable, use the CI review alone. If both are unavailable, including due to rate limits, proceed once the required CI tests pass. Recheck after each push.

Publication requires an explicit request. Only `stpork/stpork.github.io` on `main` can deploy Pages. A successful build on a fork or on `develop` verifies the artifact only. Preserve both STPlayer redirects and the deployed path list in [pages.yml](.github/workflows/pages.yml). Update `mdvu/data/release.json` with `python3 scripts/update-release.py` for a published application release. Keep installer URLs and checksums tied to the public release.
