# MDVu website

[MDVu](https://stpork.github.io/mdvu/) · [Diagram gallery](https://stpork.github.io/mdvu/diagrams/) · [Performance measurements](https://stpork.github.io/mdvu/performance/) · [Application source](https://github.com/stpork/mdvu)

This repository builds the English and Russian pages for the MDVu Markdown viewer. The [download manifest](mdvu/data/release.json) pins **MDVu 0.7.2**. The gallery and benchmark tables use the versions that produced their evidence.

| Task | Edit or inspect |
| --- | --- |
| Change a page or translation | [Page generator](scripts/build.py), [styles](mdvu/assets/site.css) and [browser behavior](mdvu/assets/site.js) |
| Check a download or update the release | [Package manifest](mdvu/data/release.json) and [release procedure](#downloads-and-release-scope) |
| Refresh diagrams or comparisons | [Evidence and synchronization](#comparison-evidence-and-synchronization) |
| Diagnose a failed deployment | [Pages workflow](.github/workflows/pages.yml) and [site checks](scripts/check.py) |

## Develop

Python 3 builds the site from committed files. Node.js runs the script and theme checks. Only the optional browser checks require Playwright. Run these commands at the repository root, then open [the local site](http://127.0.0.1:8765/mdvu/).

```sh
python3 -m unittest discover -s scripts -p 'test_*.py'
python3 scripts/build.py
python3 scripts/check.py
node --check mdvu/assets/site.js
node --check mdvu/assets/theme.js
node scripts/check-theme.cjs
python3 -m http.server 8765 --bind 127.0.0.1
```

Edit content in `scripts/build.py`, styles in `mdvu/assets/site.css` and interactions in `mdvu/assets/site.js`. Review the six generated MDVu pages, the 404 page and the redirects alongside the sources after rebuilding. CI checks deterministic output for every generated route before resolving current release assets and rebuilding for deployment.

## Browser checks

With the server running, use Node.js and Playwright to check layout at the column breakpoints, copy and selection fallback, keyboard focus, previews and SVG label bounds. The results include viewport measurements for every example and the browser version. Set `BRAVE_PATH` to the Brave executable for a local run. The default is Playwright Chromium.

```sh
npm install --prefix .qa --ignore-scripts --no-save playwright@1.66.0
.qa/node_modules/.bin/playwright install chromium
NODE_PATH="$PWD/.qa/node_modules" node scripts/check-gallery.cjs http://127.0.0.1:8765 .qa/gallery.json
```

## Pages and search

| Route | Content |
| --- | --- |
| `/mdvu/` | Downloads, screenshots, comparison, feature examples, installation and FAQ |
| `/mdvu/diagrams/` | Verified diagrams with copyable Markdown and local SVG previews |
| `/mdvu/performance/` | Cold and warm starts, memory results and measurement methods |

Russian equivalents use the prefix `/mdvu/ru/`. The sitemap covers all six canonical pages. The public menu links to Overview, Features and Diagrams. Performance and Russian pages are also accessible by direct URL.

The gallery serves pre-rendered SVGs. A shared preview dialog handles diagrams, the app screenshot, math and callouts. Check that Escape, the close control and a backdrop click all restore keyboard focus and scrolling. Keep the original and published SVG hashes distinct when fixing browser-specific rendering.

[The site checks](scripts/check.py) validate canonical URLs, language pairs, titles, descriptions, social metadata, structured data and the Google tag. Keep the existing verification and redirect files. The sitemap is available at [sitemap.xml](https://stpork.github.io/sitemap.xml).

### Redirects and fallbacks

| Legacy route | Destination |
| --- | --- |
| `/stplayer/` | [STPlayer home](https://finndebear.github.io/stplayer/) |
| `/stplayer-releases/` | [STPlayer downloads](https://finndebear.github.io/stplayer/latest/) |

The redirects discard old query strings and fragments. They use `location.replace` with HTML refresh and a direct link as fallbacks. Generate them with the same builder as the MDVu pages. Both directories must be present in the Pages artifact.

The site follows the system theme unless the visitor selects an override. The [theme check](scripts/check-theme.cjs) covers persistence, system changes and blocked storage. The [share card source](scripts/social.html) produces the 1120 × 630 preview. App icons and screenshots come from the app repository.

## Downloads and release scope

The landing page offers the universal Mac DMG and x64 Windows MSI. The highlighted download follows the detected platform and the selected screenshot tab. Portable packages link to GitHub Releases. Installer URLs, release notes and structured data use the same tagged snapshot.

1. For a published app release, use `python3 scripts/update-release.py` to refresh [release.json](mdvu/data/release.json) from GitHub. From 0.5.0 onward the script requires six packages. From 0.5.1 it also compares stable aliases with versioned assets and records sizes and SHA-256 digests.
2. Run `python3 scripts/build.py` and `python3 scripts/check.py`. Check the package filenames and digests before accepting a new snapshot. Keep benchmark build IDs independent.
3. Pull requests and pushes to `develop` validate the committed data. Deployment requires `main` on `stpork/stpork.github.io` and GitHub Actions as the Pages source. A push to `main` refreshes the release data. A manual run on `main` does so by default.

The application's release helper requests a website deployment after publishing packages. If the release API is unavailable, an authorized maintainer can deploy the previously verified snapshot by disabling **refresh_release** in the manual workflow.

## Comparison evidence and synchronization

| View | Evidence | Interpretation |
| --- | --- | --- |
| Landing comparison | [0.7.2 comparison](mdvu/data/comparison-0.7.2.json) selected by `mdvuComparison` | Pre-release binaries from `ef9e035`. The final changes were version and changelog edits. Mac and Windows share one diagram count. |
| Performance page | `mdvuEvidence` in [comparison.json](mdvu/data/comparison.json) | Signed, notarized 0.7.1 Universal app. For each cache state there are 15 Mermaid starts, three Heavy starts and one each for Light and Complete. |
| Gallery | [Gallery manifest](mdvu/data/diagram-gallery.json) and [current fixture](mdvu/data/test-diagrams-current.md) | Keep the verification build and CI record with the exported SVGs. |
| Historical comparison | [73-case fixture](mdvu/data/test-diagrams.md) and [compatibility results](mdvu/data/diagram-compatibility.json) | The seven other apps were measured on macOS only. |

The landing table shows the fastest warm Mermaid start. Windows memory is the median of three private working set samples. Mac memory is physical footprint. The performance page instead reports medians and ranges. It times WebKit readiness, while the 6 December series used screen frames. Keep the original denominators for the full study (136/192 qualified startup cells and 135/192 verified end-of-file passes). Missing measurements are not zeroes.

For competitors, `comparison.json` supplies display names and optional `reportedResults.firstMermaidMs` and `reportedResults.ramMiB` overrides for the landing table. Installed sizes come from the measurement file. Raw recordings remain outside site assets.

When publishing new verified gallery results, update the dated verification JSON and static SVG gallery, then synchronize the matching Markdown source from the app checkout. For published builds, record the release commit, manifest URL and package SHA-256 digests in the verification JSON.

```sh
python3 scripts/sync-app-docs.py /path/to/mdvu
python3 scripts/build.py
python3 scripts/check.py
```

The sync updates `mdvu/data/test-diagrams-current.md`, which the gallery offers as a download. The comparison links to the original 73-case `mdvu/data/test-diagrams.md`. The site checks the downloaded catalogue and the original tested fixture separately. The downloaded Markdown and the CI fixture must be byte-identical. The gallery evidence records the CI commit and workflow for both platforms. The gallery keeps its original export hashes. The comparison records the measured binary, package hashes and tag CI results separately. Use `--historical-protocol` only when restoring the archived benchmark protocol from its original evidence checkout. Update both language variants together.
