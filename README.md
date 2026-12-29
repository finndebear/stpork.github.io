# MDVu website

The product website for [MDVu](https://github.com/stpork/mdvu), hosted at **https://stpork.github.io/mdvu/**.

## Develop

See the [checkout guide](AGENTS.md) for the edit, verification and review workflow.

Static HTML and CSS, with small progressive-enhancement scripts. Python 3 builds the pages; Node.js checks browser scripts. No npm dependencies, framework, runtime API calls or external fonts. Every public page includes the Google tag `G-HHVQNXLXCP` for website analytics, once immediately after `<head>`.

```sh
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/build.py
python3 scripts/check.py
node --check mdvu/assets/site.js
node --check mdvu/assets/theme.js
node scripts/check-theme.cjs
python3 -m http.server 8765 --bind 127.0.0.1
```

Edit content in `scripts/build.py`, styles in `mdvu/assets/site.css` and interactions in `mdvu/assets/site.js`. Review and commit changes to the six generated pages, the 404 page and the redirects after rebuilding. CI checks deterministic output for every generated route before resolving current release assets and rebuilding for deployment.

## Browser checks

With the server running, use Node.js and Playwright to check layout at the column breakpoints, copy and selection fallback, keyboard focus, previews and SVG label bounds. The results include viewport measurements for every example and the browser version. Set `BRAVE_PATH` to the Brave executable for a local run. The default is Playwright Chromium.

```sh
npm install --prefix .qa --ignore-scripts --no-save playwright@1.66.0
.qa/node_modules/.bin/playwright install chromium
NODE_PATH="$PWD/.qa/node_modules" node scripts/check-gallery.cjs http://127.0.0.1:8765 .qa/gallery.json
```

## Pages and search

The landing page has the app screenshot, Comparison table, overview, Features, installation and FAQ. The menu contains only **Overview, Features, Diagrams**. Features opens with ArchiMate under Architecture, followed by Classes, Flowcharts, Sequence, Math and Callouts tabs, followed by a More… link to the diagram gallery, then the six supported diagram families and Markdown dialects. Diagram examples reuse static SVGs from the verified catalogue; no rendering engine is loaded by the website.

`/mdvu/diagrams/` contains the current verified examples, each with its Markdown source and an SVG exported from MDVu. The published SVGs include browser-specific fixes for viewport sizing, label rendering and readability. The gallery manifest records hashes for the original exports and the published files. A visible corner control enlarges every rendered diagram on the landing page or gallery, and the app screenshot. Math and Callouts use the same dialog with a scaled copy of their rendered content. It preserves aspect ratio within both viewport dimensions, closes with Escape/×/backdrop, and restores keyboard focus and scrolling. `/mdvu/performance/` holds detailed cold/warm results and methodology. Russian equivalents live under `/mdvu/ru/`. Performance and Russian pages are available by direct URL and have no entry in the public navigation or English language switcher. All six canonical pages permit indexing and are listed in the sitemap, as requested.

Every page has a distinct title/description, canonical URL, Open Graph/Twitter metadata and SoftwareApplication/WebPage structured data. Search copy uses Markdown viewer, MD viewer and MD file viewer in context. Fast/compact wording describes the product design; no universal fastest-app or memory claim is inferred from a single observation. Keep root redirects and Google verification intact. Submit **https://stpork.github.io/sitemap.xml** in Search Console after publishing.

The legacy STPlayer entry point `/stplayer/` redirects to `https://finndebear.github.io/stplayer/`, and `/stplayer-releases/` redirects to `https://finndebear.github.io/stplayer/latest/`. Both redirects are unconditional and use `location.replace`, discarding query strings and fragments. Both pages also include an immediate HTML refresh and a direct link for browsers without JavaScript. Generate them with `scripts/build.py`; the Pages workflow includes both directories in its public artifact. They are served by this public user site while the original STPlayer repositories remain private.

The site follows system light/dark mode and supports a persistent manual override. Tabs, clipboard copy and a shared screenshot/SVG preview are progressive enhancements; content remains available without JavaScript. `scripts/check-theme.cjs` checks storage and system-change behavior. The share card is 1120×630, generated from `scripts/social.html`; icons and app screenshots originate from the application repo.

## Downloads and release scope

The hero and installation section each provide **macOS · DMG** and **Windows · MSI** buttons. **Other versions · portable ZIPs** links to GitHub Releases. Both installer links come from verified public release assets. The browser's operating system selects the highlighted download and the matching screenshot tab; choosing another screenshot tab switches the highlight too.

Download buttons, release notes and structured data use tagged URLs from `mdvu/data/release.json`. The site keeps serving the version shown on the page until a new snapshot passes validation. GitHub also hosts stable-name copies for clients that explicitly follow the latest release.

Refresh the snapshot with `python3 scripts/update-release.py` and regenerate the site. From 0.5.0 the script requires all six packages (macOS DMG, ARM/Universal/Intel ZIPs, Windows x64 MSI and ZIP). From 0.5.1 it verifies the stable copies against the originals and records each original's byte size and SHA-256 digest. Measurements retain their own test-build identities.

Pull requests and `develop` pushes verify the committed snapshot without calling the release API or deploying. Only a `main` push or a manual **Deploy MDVu website** run on `main` can publish. Both refresh release data by default. The application publish helper dispatches the workflow after release. For a manual tag, dispatch it after publication. If the API is unavailable or the latest release fails validation, verify the committed snapshot and disable **refresh_release** on a manual run to publish that snapshot. Use GitHub Actions as the Pages source.

## Comparison evidence and synchronization

The MDVu row pairs Mac and Windows results for installed size (Universal app or x64 EXE), warm Light memory, fastest warm Mermaid start and diagram count. Windows figures in parentheses use the median of three private working set measurements and the best of 15 WebView2 starts. Mac memory uses physical footprint. In `comparison.json`, `mdvuComparison` selects the landing row. Keep its tested commit, actual build version, CI run and raw samples together. The 0.7.2 row uses the pre-release binaries from `ef9e035`, before only the version and changelog changed. The `mdvuEvidence` field selects the separate four-document study on the performance page. The 0.7.1 study used the signed and notarized Universal application. For each cache state, Mermaid includes all 15 measured starts (three initial runs and twelve in an alternating comparison), Heavy has three starts, Light and Complete have one each. The performance page shows the medians and ranges. Timing uses WebKit readiness. The 6 December series used screen frames. The other seven apps use `mdvu/data/verification-2026-10-19.json`, with `full-pass-performance.json` as a fallback. `diagram-compatibility.json` preserves their original 73-case results. Competitor results are macOS-only. The full study has 136/192 qualified startup cells and 135/192 verified EOF passes. The detailed page and report retain missing outcomes and historical methods.

For competitors, `comparison.json` supplies display names and optional `reportedResults.firstMermaidMs` and `reportedResults.ramMiB` overrides for the landing table. Installed sizes come from the measurement file. Raw recordings remain outside site assets.

When publishing new verified gallery results, update the dated verification JSON and static SVG gallery, then synchronize the matching Markdown source from the app checkout. For published builds, record the release commit, manifest URL and package SHA-256 digests in the verification JSON.

```sh
python3 scripts/sync-app-docs.py /path/to/mdvu
python3 scripts/build.py
python3 scripts/check.py
```

The sync updates `mdvu/data/test-diagrams-current.md`, which the gallery offers as a download. The comparison links to the original 73-case `mdvu/data/test-diagrams.md`. The site checks the downloaded catalogue and the original tested fixture separately. The downloaded Markdown and the CI fixture must be byte-identical. The gallery evidence records the CI commit and workflow for both platforms. The gallery keeps its original export hashes. The comparison records the measured binary, package hashes and tag CI results separately. Use `--historical-protocol` only when restoring the archived benchmark protocol from its original evidence checkout. Update both language variants together.
