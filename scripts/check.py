#!/usr/bin/env python3
"""Static release checks for links, localization, metadata and page budgets."""
from pathlib import Path
from statistics import median
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import hashlib
import json
import re
from datetime import date
from urllib.robotparser import RobotFileParser
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.ids = set(); self.links = []; self.images = []; self.meta = {}; self.tags=[]
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs); self.tags.append((tag,a))
        if 'id' in a:
            assert a['id'] not in self.ids, f'Duplicate id: {a["id"]}'
            self.ids.add(a['id'])
        if tag == 'meta': self.meta[a.get('name',a.get('property',''))] = a.get('content')
        if tag in ['a','link'] and 'href' in a: self.links.append(a['href'])
        if tag in ['img','script'] and 'src' in a: self.links.append(a['src'])
        if tag == 'img':
            assert 'alt' in a and 'width' in a and 'height' in a
        if 'srcset' in a: self.links += [item.strip().split()[0] for item in a['srcset'].split(',')]

public_pages = [ROOT/'index.html', ROOT/'ru/index.html', ROOT/'404.html',
                ROOT/'stplayer/index.html', ROOT/'stplayer-releases/index.html',
                *sorted((ROOT/'mdvu').rglob('*.html'))]
google_loader = 'https://www.googletagmanager.com/gtag/js?id=G-HHVQNXLXCP'
for file in public_pages:
    source = file.read_text()
    head = source.split('<head>', 1)[1].split('</head>', 1)[0]
    assert head.lstrip().startswith('<!-- Google tag (gtag.js) -->\n<script async src="'+google_loader+'"></script>'), file
    assert source.count('https://www.googletagmanager.com/gtag/js') == 1, file
    assert re.findall(r"gtag\(\s*['\"]config['\"]\s*,\s*['\"]([^'\"]+)['\"]", source) == ['G-HHVQNXLXCP'], file
    assert "gtag('config', 'G-HHVQNXLXCP');" in head, file
print(f'PASS Google tag: exactly once immediately after <head> on all {len(public_pages)} public pages')

gallery_data = json.loads((ROOT/'mdvu/data/diagram-gallery.json').read_text())
gallery = gallery_data['cases']
gallery_ids = {case['id'] for case in gallery}
current = json.loads((ROOT/'mdvu/data/verification-2026-12-06.json').read_text())
verification_url = '/mdvu/data/verification-2026-12-06.json'
assert len(gallery_ids) == len(gallery)
gallery_proof = gallery_data.get('catalogueVerification')
catalogue = (ROOT/'mdvu/data/test-diagrams-current.md').read_bytes()
gallery_url = gallery_proof['evidence']
assert re.fullmatch(r'/mdvu/data/verification-\d{4}-\d{2}-\d{2}\.json', gallery_url)
gallery_study = json.loads((ROOT / gallery_url.lstrip('/')).read_text())
assert gallery_proof['version'] == gallery_study['version'] == '0.7.0'
assert gallery_proof['stage'] == gallery_study['stage'] == 'candidate'
assert re.fullmatch(r'[0-9a-f]{40}', gallery_proof['commit']) and gallery_proof['commit'] == gallery_study['catalogue']['ciCommit']
assert gallery_proof['rendered'] == {'macOS': len(gallery), 'Windows': len(gallery)}
assert gallery_proof['workflow'] == gallery_study['catalogue']['workflow']
assert re.fullmatch(r'https://github\.com/stpork/mdvu/actions/runs/\d+', gallery_proof['workflow'])
assert sorted(gallery_ids) == gallery_study['catalogue']['windowsVisibleCases']
for platform in ('macOS', 'Windows'):
    for audit in ('catalogue','visible-before-zoom'):
        assert re.fullmatch('[a-f0-9]{64}', gallery_study['catalogue']['ciReportSha256'][platform][audit])
assert gallery_proof['fixtureSha256'] == hashlib.sha256(catalogue).hexdigest()
examples = re.findall(r'^## (D\d{3}).*?\n\n```(\w+)\n(.*?)\n```', catalogue.decode(), re.M | re.S)
assert examples == [(c['id'], c['language'], c['source']) for c in gallery]
assert {'D116', 'D117', 'D118', 'D119'} <= gallery_ids
for case in gallery:
    svg = (ROOT/case['svg'].lstrip('/')).read_bytes()
    assert hashlib.sha256(svg).hexdigest() == case['svgSha256']
    assert re.fullmatch('[0-9a-f]{64}', case['nativeSvgSha256'])
    root = ET.fromstring(svg)
    _, _, width, height = map(float, root.attrib['viewBox'].split())
    assert abs(width - case['width']) < .02 and abs(height - case['height']) < .02, case['id']
    assert (float(root.attrib['width']), float(root.attrib['height'])) == (width, height), case['id']
    assert {'width:100%', 'height:100vh'} <= set(root.attrib['style'].split(';')), case['id']
    for box in root.iter('{http://www.w3.org/2000/svg}foreignObject'):
        assert len(box) and all(child.tag.startswith('{http://www.w3.org/1999/xhtml}') for child in box), case['id']
    assert hashlib.sha256(case['source'].encode()).hexdigest() == case['sourceSha256']

comparison = json.loads((ROOT/'mdvu/data/comparison.json').read_text())
study_url = comparison['mdvuEvidence']
assert re.fullmatch(r'/mdvu/data/verification-\d{4}-\d{2}-\d{2}\.json', study_url)
study = json.loads((ROOT / study_url.lstrip('/')).read_text())
assert study_url == f"/mdvu/data/verification-{date.fromisoformat(study['verifiedAt'])}.json"
assert study['stage'] == 'release'
assert study['commit'] == study['release']['commit'] == study['catalogue']['ciCommit']
assert study['macOS']['binarySha256'] == study['release']['macOSUniversalBinarySha256']
assert study['macOS']['installedBytes'] == study['release']['macOSUniversalInstalledBytes']
assert sorted(gallery_ids) == study['catalogue']['windowsVisibleCases']
assert re.fullmatch(r'https://github\.com/stpork/mdvu/actions/runs/\d+', study['catalogue']['workflow'])
for platform in ('macOS', 'Windows'):
    for audit in ('catalogue', 'visible-before-zoom'):
        assert re.fullmatch('[a-f0-9]{64}', study['catalogue']['ciReportSha256'][platform][audit])

mac, win = study['macOS'], study['windows']
assert len(win['mermaidWarmMs']) == len(mac['mermaidTiming']['warm']['samples'])
assert len(win['lightWarmRamMiB']) == 3
assert min(win['mermaidWarmMs'] + win['lightWarmRamMiB']) > 0
assert win['exeBytes'] > 0 and re.fullmatch('[a-f0-9]{64}', win['binarySha256'])
assert win['package'] == f"mdvu-{study['version']}-windows-x86_64.zip"
assert win['package'] in {p['name'] for p in study['release']['packages']}

# The landing page uses its own two-platform run. The full performance study
# and gallery retain the exact builds, source hashes and release they measured.
landing_path = comparison['mdvuComparison']
assert re.fullmatch(r'/mdvu/data/comparison-\d+\.\d+\.\d+\.json', landing_path)
landing = json.loads((ROOT / landing_path.lstrip('/')).read_text())
assert landing_path == f"/mdvu/data/comparison-{landing['releaseVersion']}.json"
assert re.fullmatch('[0-9a-f]{40}', landing['commit'])
assert re.fullmatch(r'https://github\.com/stpork/mdvu/actions/runs/\d+', landing['run'])
assert landing['catalogueSha256'] == study['catalogue']['fixtureSha256']
for key in ('light', 'diagram'):
    assert landing['documents'][key] == study['macOS']['measurements'][key]['warm']['sourceSha256']
landing_mac, landing_win = landing['macOS'], landing['windows']
assert landing_mac['installedBytes'] > 0 and landing_win['exeBytes'] > 0
for platform in (landing_mac, landing_win):
    assert platform['catalogueCount'] == len(gallery_ids)
    for digest in ('binarySha256', 'archiveSha256'):
        assert re.fullmatch('[0-9a-f]{64}', platform[digest])
    for phase in ('warm', 'cold'):
        timing = platform['timing'][phase]
        samples = timing['samplesMs']
        assert len(samples) == 15 and min(samples) > 0
        assert (timing['bestMs'], timing['medianMs'], timing['maxMs']) == (min(samples), median(samples), max(samples))
assert len(landing_mac['ramWindowMiB']) >= 3 and min(landing_mac['ramWindowMiB']) > 0
assert landing_mac['ramMiB'] == round(median(landing_mac['ramWindowMiB']), 3)
assert len(landing_win['ramWindows']) == 3
for window in landing_win['ramWindows']:
    assert len(window['samplesMiB']) >= 3 and min(window['samplesMiB']) > 0
    assert window['medianMiB'] == round(median(window['samplesMiB']), 3)
assert landing_win['ramMiB'] == median(w['medianMiB'] for w in landing_win['ramWindows'])

seo_titles = set()
seo_descriptions = set()
linked_page_ids = {}
verification_path = ROOT/'mdvu/data/verification-2026-10-19.json'
if verification_path.exists():
    verification = json.loads(verification_path.read_text())
    assert verification['complete'] and verification['date'] == '2026-10-19'
    names = {app['name'] for app in verification['apps']}
    assert len(names) == 8
    rows = verification['measurements']
    keys = {(r['app'], r['fixture'], r['cacheState']) for r in rows}
    assert len(keys) == len(rows) == 38
    assert all((name, fixture, phase) in keys for name in names for fixture in ['common-test-light.md', 'diagram-control.md'] for phase in ['cold', 'warm'])
    for row in rows:
        assert row['verifiedEOF'] and 'all XPC/system services' in row['samplerAttribution']
        assert re.fullmatch('[0-9a-f]{64}', row['sourceSha256'])
        assert row['memory']['peakMiBFullPass'] >= row['memory']['medianMiBAt8s'] > 0
        if row['fixture'] in ['test-complete.md', 'test-heavy.md']:
            assert row['memory']['medianMiBAfterEOF'] > 0
        if row['app'] == 'MD Viewer' and row['fixture'] == 'diagram-control.md':
            assert 'launchToContentMs' not in row['timing']
        elif row['fixture'] in ['common-test-light.md', 'diagram-control.md']:
            assert row['timing']['launchToContentMs'] > 0
    for fixture in {r['fixture'] for r in rows}:
        assert len({r['sourceSha256'] for r in rows if r['fixture'] == fixture}) == 1
    assert {row['app'] for row in verification['empty']} == {'MDVu', 'MacDown 3000'}
    print('PASS current comparison: complete pairs, consistent inputs, process ownership and explicit timing scope')
for lang in ('en','ru'):
 for section in ('','performance/','diagrams/'):
    rel = 'mdvu/' + ('ru/' if lang=='ru' else '') + section + 'index.html'
    source = (ROOT/rel).read_text(); page = Page(source)
    title = re.search(r'<title>(.*?)</title>', source).group(1)
    assert title not in seo_titles and page.meta['description'] not in seo_descriptions, 'Duplicate page search text'
    seo_titles.add(title); seo_descriptions.add(page.meta['description'])
    assert 15 <= len(title) <= 90 and 'MDVu' in title
    assert page.meta['og:title'] == page.meta['twitter:title'] == title.replace('&amp;', '&')
    assert page.meta['og:description'] == page.meta['twitter:description'] == page.meta['description']
    assert source.startswith('<!doctype html>')
    assert f'<html lang="{lang}">' in source
    assert sum(tag=='h1' for tag,_ in page.tags)==1
    assert page.meta['google-site-verification']=='8hoHZ7azFNVSv9x07AUhAS5xpXH3vrk-LlH07z-cgBc'
    assert source.index('google-site-verification') < source.index('</head>') < source.index('<body>')
    assert 90 <= len(page.meta['description']) <= 180
    assert page.meta['twitter:card']=='summary_large_image'
    assert page.meta['color-scheme']=='light dark'
    assert source.index('/mdvu/assets/theme.js') < source.index('/mdvu/assets/site.css')
    assert sum(tag=='button' and 'data-theme-toggle' in attrs for tag,attrs in page.tags)==1
    assert 'class="language"' not in source if lang=='en' else 'hreflang="en">EN</a>' in source
    assert not any(tag=='link' and a.get('rel')=='alternate' for tag,a in page.tags)
    assert 'noindex' not in page.meta['robots'] and 'index' in page.meta['robots']
    if lang == 'en':
        assert '/mdvu/ru/' not in source
    structured = source.split('<script type="application/ld+json">')[1].split('</script>')[0]
    data=json.loads(structured)
    assert data['@graph'][0]['offers']['price']=='0'
    app = data['@graph'][0]
    release_metadata = json.loads((ROOT/'mdvu/data/release.json').read_text())
    assert app['softwareVersion'] == release_metadata['version']
    repo = 'https://github.com/stpork/mdvu'
    version = release_metadata['version']
    assert app['releaseNotes'] == release_metadata['url'] == f'{repo}/releases/tag/v{version}'
    for suffix, package in release_metadata['packages'].items():
        assert package['url'] == f'{repo}/releases/download/v{version}/mdvu-{version}-{suffix}'
        if tuple(map(int, version.split('.'))) >= (0, 5, 1):
            assert re.fullmatch('[0-9a-f]{64}', package['sha256'])
    assert '/releases/latest/download/' not in source
    assert app['isAccessibleForFree'] and app['sameAs'] == 'https://github.com/stpork/mdvu'
    assert set(app['downloadUrl']) == {release_metadata['packages'][p]['url'] for p in ['macos.dmg', 'windows-x86_64.msi'] if p in release_metadata['packages']}
    assert len(app['featureList']) >= 3 and 'keywords' not in page.meta
    assert data['@graph'][2]['@type']=='WebPage'
    assert data['@graph'][2]['inLanguage']==lang
    canonical_url = 'https://stpork.github.io/mdvu/' + ('ru/' if lang=='ru' else '') + section
    assert page.meta['og:url']==canonical_url
    assert data['@graph'][0]['url']=='https://stpork.github.io/mdvu/'
    assert data['@graph'][2]['url']==canonical_url
    if section:
        breadcrumb = data['@graph'][-1]
        assert breadcrumb['@type'] == 'BreadcrumbList'
        assert [item['position'] for item in breadcrumb['itemListElement']] == [1, 2]
        assert breadcrumb['itemListElement'][-1]['item'] == canonical_url
    screenshots = data['@graph'][0]['screenshot']
    if isinstance(screenshots, str):
        screenshots = [screenshots]
    for image_url in [page.meta['og:image'], page.meta['twitter:image'], data['@graph'][0]['image'], *screenshots]:
        parsed_image = urlsplit(image_url)
        assert parsed_image.netloc=='stpork.github.io' and parsed_image.path.startswith('/mdvu/assets/')
        assert (ROOT / parsed_image.path.lstrip('/')).is_file(), 'Missing SEO image: '+image_url
    if not section:
        assert 'MDVu' in source.split('<h1')[1].split('</h1>')[0]
        assert sum(tag=='details' for tag,_ in page.tags)>=6
        hero_images = [attrs for tag, attrs in page.tags if tag == 'img' and attrs.get('class') == 'app-screenshot']
        assert hero_images[0]['loading'] == 'eager' and hero_images[0]['fetchpriority'] == 'high'
    for link in page.links:
        parsed=urlsplit(link)
        if parsed.scheme or parsed.netloc: continue
        if parsed.path:
            target = ROOT / unquote(parsed.path).lstrip('/') if parsed.path.startswith('/') else (ROOT/rel).parent / parsed.path
            if parsed.path.endswith('/'): target /= 'index.html'
            assert target.is_file(), f'{rel}: missing {link}'
            if parsed.fragment and target.suffix == '.html':
                if target not in linked_page_ids: linked_page_ids[target] = Page(target.read_text()).ids
                assert parsed.fragment in linked_page_ids[target], f'{rel}: missing target anchor {link}'
        elif parsed.fragment:
            assert parsed.fragment in page.ids, f'{rel}: missing anchor {link}'
    release = json.loads((ROOT/'mdvu/data/release.json').read_text())
    if not section:
        version_label = (f"The installers on this page are for MDVu {release['version']}." if lang == 'en'
                         else f"На странице доступны установщики MDVu {release['version']}.")
        assert version_label in source, f'{rel}: stable release version is missing from the FAQ'
        mac_help = source.split('id="macos-first-launch"', 1)[1].split('</details>', 1)[0]
        signed = tuple(map(int, release['version'].split('.'))) >= (0, 7, 0)
        assert ('Developer ID' in mac_help) == signed and 'Apple' in mac_help
        assert ('Open Anyway' in mac_help if lang == 'en' else 'Всё равно открыть' in mac_help) != signed
        assert f"MDVu {release['version']}" in mac_help and 'com.apple.quarantine' not in source
        windows_arrow = '↓' if 'windows-x86_64.msi' in release['packages'] else '↗'
        assert source.count('macOS · DMG ↓') == 2 and source.count('Windows · MSI '+windows_arrow) == 2
        portable = 'Other versions · portable ZIPs' if lang == 'en' else 'Другие версии · переносимые ZIP-архивы'
        assert source.count(portable) == 2
        for platform in ['mac', 'win']:
            panel = source.split(f'id="screenshot-{platform}"', 1)[1].split('>', 1)[0]
            assert 'hidden' not in panel
        assert release['packages']['macos.dmg']['url'] in page.links
        if 'windows-x86_64.msi' in release['packages']:
            for package in ['macos.dmg', 'windows-x86_64.msi']:
                assert source.count('href="'+release['packages'][package]['url']+'" download') == 2
        assert 'id="comparison"' in source and 'class="landing-table"' in source
        comparison_rows = source.split('class="landing-table"', 1)[1].split('<tbody>', 1)[1].split('</tbody>', 1)[0]
        note = ('Measured on Mac. ¹ - Measured on Windows.' if lang == 'en'
                else 'Измерено на Mac. ¹ — Измерено на Windows.')
        assert f'id="platform-note">{note}</p>' in source
        assert study_url not in page.links
        assert all(tag != 'small' for tag, _ in Page(comparison_rows).tags)
        row = comparison_rows.split('</tr>', 1)[0]
        assert '<table class="landing-table" aria-describedby="platform-note">' in source
        assert f'>MDVu {landing["releaseVersion"]}</th>' in row and landing['commit'][:7] in row
        count = len(gallery_ids)
        unit = 's' if lang == 'en' else 'с'
        values = [(f"{landing_mac['installedBytes']/1048576:.2f}", f"{landing_win['exeBytes']/1048576:.2f}"),
                  (f"{landing_mac['ramMiB']:.0f}", f"{landing_win['ramMiB']:.0f}"),
                  (f"{landing_mac['timing']['warm']['bestMs']/1000:.2f} {unit}",
                   f"{landing_win['timing']['warm']['bestMs']/1000:.2f} {unit}")]
        assert row.endswith(f'<td>{count}/{count}</td>')
        assert comparison_rows.count('¹') == comparison_rows.count('class="win-result"') == len(values)
        assert re.findall(r'<td>([^<]*) <span class="win-result">\(([^<]+)¹\)</span></td>', row) == values
        assert source.split('class="landing-table"', 1)[1].split('</thead>', 1)[0].count('<strong>') == 5
        assert source.index('id="comparison"') < source.index('id="why"')
        assert all(p.get('displayName', p['name']) in source for p in comparison['products'])
        assert ('/mdvu/' + ('ru/' if lang=='ru' else '') + 'performance/') not in page.links
        assert 'Cold &amp; warm starts' not in source and 'comparison-details' not in source
        assert 'N/A' in source
        assert ('>First diagram</span>' if lang == 'en' else '>Первая диаграмма</span>') in source
        assert ('Diagrams ↗</a>' if lang == 'en' else 'Диаграммы ↗</a>') in source
        assert source.index('class="hero-visual"') < source.index('id="comparison"')
    elif section=='performance/':
        assert all(p.get('displayName', p['name']) in source for p in comparison['products'])
        assert ('Быстродействие' if lang=='ru' else 'Performance') in source
        assert 'MDVu · 06.12.2026' in source
        assert f"/commit/{current['commit']}" in source
        assert study_url in page.links and f"MDVu {study['version']}" in source
        assert study['release']['manifest'] in page.links
        assert f"/commit/{study['commit']}" in source
        assert verification_url in page.links
    else:
        cards=[a for tag,a in page.tags if tag=='article' and 'diagram-card' in a.get('class','')]
        assert {a["id"] for a in cards} == gallery_ids
        assert {'#mermaid', '#plantuml', '#zenuml-graphviz'} <= set(page.links)
        copy_targets = {attrs['data-copy-source'] for tag, attrs in page.tags if tag == 'button' and 'data-copy-source' in attrs}
        assert copy_targets == {case_id + '-source' for case_id in gallery_ids} <= page.ids
        for row_type, row in re.findall(r'<div class="diagram-row( diagram-row-wide)?">(.*?)(?=<div class="diagram-row|</section>)', source, re.S):
            assert row.count('<article ') == (1 if row_type else 2), f'{rel}: unbalanced diagram row'
        assert page.meta['description'].startswith(f'{len(gallery)} ')
        assert len([a for tag,a in page.tags if tag=='img' and '/diagrams/' in a.get('src','')])==len(gallery)
        assert 'Source on GitHub' not in source
        diagram_urls = {case['svg'] + '?v=' + case['svgSha256'][:12] for case in gallery}
        assert {a['href'] for tag, a in page.tags if tag == 'a' and 'data-preview' in a} == diagram_urls
        assert {a['src'] for tag, a in page.tags if tag == 'img' and '/diagrams/' in a.get('src', '')} == diagram_urls
        assert 'class="image-dialog"' in source
        assert gallery_url in page.links and gallery_proof['version'] in source
        assert gallery_proof['workflow'] in page.links
        if lang == 'ru' and len(gallery) == 84:
            assert page.meta['description'].startswith('84 примера ') and '84 примеров' not in source
        assert {'#D116', '#D117', '#D118', '#D119'} <= set(page.links)
    assert not re.search(r'MDVu[^<\n]{0,20}\bpreview\b|\bpreview (?:verification|packages|results)\b|предварительн\w* сборк', source, re.I)
    assert not re.search(r'0\.6\.0|\bM1\b|M4 Pro', source), rel
    assert '/mdvu/data/measurements.json' not in page.links
    assert all(removed not in source for removed in ['class="release"', 'class="enlarge"', 'proof-strip', 'size-section', 'measurement-cards', '37 × 2', 'warm scroll', 'тёплый скролл', 'Замеры', 'Less app.', 'Меньше лишнего.'])
    assert (ROOT/rel).stat().st_size < (170000 if section=='diagrams/' else 65000)
    print(f'PASS {rel}: metadata, verification, language links, structured data, internal links, image dimensions')
# Validate the actual search-engine signals together, not just XML syntax.
ORIGIN = 'https://stpork.github.io'
BASE = ORIGIN + '/mdvu'
NS = {'sm':'http://www.sitemaps.org/schemas/sitemap/0.9', 'xhtml':'http://www.w3.org/1999/xhtml'}
expected_pages = {BASE+'/'+s:ROOT/('mdvu/'+s+'index.html') for s in ('','performance/','diagrams/','ru/','ru/performance/','ru/diagrams/')}
robots = RobotFileParser()
robots.parse((ROOT/'robots.txt').read_text().splitlines())
assert ORIGIN+'/sitemap.xml' in (robots.site_maps() or [])
assert robots.can_fetch('Googlebot', ORIGIN+'/sitemap.xml')
sitemap_data = (ROOT/'sitemap.xml').read_bytes()
assert len(sitemap_data) < 50 * 1024 * 1024
sitemap_data.decode('utf-8')
sitemap = ET.fromstring(sitemap_data)
assert sitemap.tag == '{'+NS['sm']+'}urlset'
entries = sitemap.findall('sm:url', NS)
assert 0 < len(entries) <= 50000
listed = [entry.findtext('sm:loc', namespaces=NS) for entry in entries]
assert len(listed) == len(set(listed)), 'Duplicate sitemap URLs'
assert set(listed) == set(expected_pages), 'Only canonical, indexable pages belong in sitemap'
for entry in entries:
    loc = entry.findtext('sm:loc', namespaces=NS)
    parsed = urlsplit(loc)
    assert parsed.scheme == 'https' and parsed.netloc == 'stpork.github.io'
    assert not parsed.query and not parsed.fragment
    date.fromisoformat(entry.findtext('sm:lastmod', namespaces=NS))
    section = parsed.path.removeprefix('/mdvu/').removeprefix('ru/')
    variants = {'en': f'{BASE}/{section}', 'ru': f'{BASE}/ru/{section}', 'x-default': f'{BASE}/{section}'}
    alternate_elements = entry.findall('xhtml:link', NS)
    assert len(alternate_elements) == len(variants)
    assert all(a.get('rel') == 'alternate' for a in alternate_elements)
    alternates = {a.get('hreflang'):a.get('href') for a in alternate_elements}
    assert alternates == variants, 'Incomplete or mismatched sitemap hreflang'
    page = Page(expected_pages[loc].read_text())
    canonical = [a.get('href') for tag,a in page.tags if tag=='link' and a.get('rel')=='canonical']
    assert canonical == [loc], 'Sitemap URL must equal page canonical'
    html_alternates = {a.get('hreflang'):a.get('href') for tag,a in page.tags if tag=='link' and a.get('rel')=='alternate'}
    assert not html_alternates, 'Localized variants are declared once, in the sitemap'
    assert robots.can_fetch('Googlebot', loc)
    for directive in ('robots','googlebot'):
        assert 'noindex' not in page.meta.get(directive,'').lower()
print('PASS sitemap: six indexable canonical pages with reciprocal English and Russian variants')
# Old entry points must lead directly to the canonical route, without loops.
for rel,target in [('index.html','/mdvu/'),('ru/index.html','/mdvu/ru/')]:
    source = (ROOT/rel).read_text()
    redirect = Page(source)
    assert redirect.meta['google-site-verification']=='8hoHZ7azFNVSv9x07AUhAS5xpXH3vrk-LlH07z-cgBc'
    canonical = [a.get('href') for tag,a in redirect.tags if tag=='link' and a.get('rel')=='canonical']
    assert canonical == [ORIGIN+target]
    refresh = [a.get('content') for tag,a in redirect.tags if tag=='meta' and a.get('http-equiv')=='refresh']
    assert refresh == ['0;url='+target]
    assert target in redirect.links and 'location.search + location.hash' in source
    assert not any(tag=='h1' for tag,_ in redirect.tags)
    assert robots.can_fetch('Googlebot', ORIGIN+'/'+rel.replace('index.html',''))
    if rel == 'index.html':
        assert ORIGIN+target in expected_pages
    else:
        assert 'noindex' in redirect.meta['robots']
print('PASS migration: root and old Russian URL redirect to canonical pages, verification retained')
for route, stplayer_target in (
    ('stplayer', 'https://finndebear.github.io/stplayer/'),
    ('stplayer-releases', 'https://finndebear.github.io/stplayer/latest/'),
):
    source = (ROOT/route/'index.html').read_text()
    redirect = Page(source)
    canonical = [a.get('href') for tag,a in redirect.tags if tag=='link' and a.get('rel')=='canonical']
    refresh = [a.get('content') for tag,a in redirect.tags if tag=='meta' and a.get('http-equiv')=='refresh']
    assert canonical == [stplayer_target]
    assert refresh == ['0;url='+stplayer_target]
    assert stplayer_target in redirect.links
    assert 'location.replace('+json.dumps(stplayer_target)+');' in source
    assert 'location.search' not in source and 'location.hash' not in source
    assert 'noindex' in redirect.meta['robots']
print('PASS STPlayer migration: both old entry points redirect to the new website')
assert (ROOT/'mdvu/assets/site.js').stat().st_size < 5500
assert (ROOT/'mdvu/assets/theme.js').stat().st_size < 4000
for platform in ('mac', 'win'):
    for variant in ('', '-dark'):
        base = ROOT/f'mdvu/assets/mdvu-{platform}{variant}'
        assert base.with_suffix('.webp').stat().st_size < 200000
        assert base.with_name(base.name+'-720.webp').stat().st_size < 80000
        with base.with_suffix('.png').open('rb') as image:
            header = image.read(24)
        assert header[:8] == b'\x89PNG\r\n\x1a\n'
        assert (int.from_bytes(header[16:20], 'big'), int.from_bytes(header[20:24], 'big')) == (2560, 1440)
print('PASS sitemap and asset budgets')
for doc in ['BENCHMARK-PROTOCOL.md','comparison-history-2026-10-17.md']:
    file = ROOT/'mdvu/data'/doc
    for ref in re.findall(r'\]\(([^)\n]+)\)', file.read_text()):
        parsed = urlsplit(ref)
        if not parsed.scheme and parsed.path:
            assert (file.parent/unquote(parsed.path)).is_file(), f'{doc}: missing document/evidence {ref}'
print('PASS downloadable documentation/evidence links and distinct SEO text')

# A source/error panel or blocked trial must never become a numeric paint result.
performance = json.loads((ROOT/'mdvu/data/performance.json').read_text())
records = performance['measurements']
assert len(records) == 90 and len({x['label'] for x in records}) == 90
assert len(performance['apps']) == 7 and all('Marked' not in a['name'] for a in performance['apps'])
for app in performance['apps']:
    own = [x for x in records if x['app'] == app['name']]
    assert sum(x['group']=='common' for x in own) == 5
    assert sum(x['group']=='original' for x in own) == 5
    assert sum(x['group']=='launch' for x in own) == 1
for row in records:
    assert row['writerDroppedFrames'] == 0
    assert row['memorySamplesAt8s'] >= 3 and row['peakMemoryMiBFirst8s'] >= row['memoryMiBAt8s'] > 0
    assert len(row['sourceSha256']) == 64
    if row['status'] == 'observed':
        lo,hi = row['firstPaintFrameBracketMs']
        # MP4 timebase quantization can shift decoded PTS slightly from the captured timestamp.
        assert 0 <= lo and lo-3 <= row['dispatchToContentMs'] <= hi+3
    else:
        assert row['dispatchToContentMs'] is None and row['launchToContentMs'] is None
assert not list((ROOT/'mdvu').rglob('*.mp4')), 'Test-window recordings must stay local, outside website assets'
print('PASS performance: 90 selections, identical workload counts, frame bounds, memory windows, explicit exclusions')

# Current single-document, cache-cold/warm study: never silently promote pilots.
full = json.loads((ROOT/'mdvu/data/full-pass-performance.json').read_text())
assert len(full['apps']) == 8 and full['plannedAppFixturePhaseCells'] == 192
valid = [m for m in full['measurements'] if m.get('selectedForComparison')]
cells = {(m['app'],m['fixture'],m['cacheState']) for m in valid}
assert len(cells) == len(valid) == full['selectedMeasurementCells']
assert sum(m['eofVerified'] for m in valid)==full['verifiedCanonicalCells']
assert all(m['profileEligible'] and m['singleDocument'] and m['canonicalSeries'] and (m['eofVerified'] or m.get('startupOnlyReview')) and not m['measurementExcluded'] for m in valid)
for m in valid:
    assert m['actualInputSha256'] == m['sourceSha256']
    ram=m['memory']
    assert 0 < ram['medianMiBAt8s'] <= ram['peakMiBFirst8s'] <= ram['peakMiBFullPass']
    timing=m['timing']
    if 'launchToContentMs' in timing:
        assert timing['analysisSchema'] == 7 and timing['launchToContentMs'] > 0
        lo,hi=timing['firstPaintFrameBracketMs']
        assert lo <= timing['dispatchToContentMs'] <= hi+0.001
    if m['cacheState'] == 'warm':assert (m['app'],m['fixture'],'cold') in cells
handled=len(cells)+2*len(full.get('terminalOutcomes',[]))
assert handled==full.get('handledAppFixturePhaseCells',len(cells))
assert full['status'] != 'complete' or handled==192
matrix=json.loads((ROOT/'mdvu/data/diagram-compatibility.json').read_text())
assert matrix['schema']==4 and len(matrix['cases'])==73 and len(matrix['applications'])==8
assert hashlib.sha256((ROOT/'mdvu/data/test-diagrams.md').read_bytes()).hexdigest() == matrix['documentSha256']
for app in matrix['applications'].values():
    assert len(app['results'])==73 and sum(app['summary'].values())==73
    assert all(set(c['evidence'])=={'cold','warm'} for c in app['results'].values())
assert {c['id'] for c in matrix['cases']} <= gallery_ids
assert current['stage'] == 'release'
assert re.fullmatch('[0-9a-f]{40}', current['commit'])
assert current['releaseManifest'] == f"https://github.com/stpork/mdvu/releases/download/v{current['version']}/release-manifest.json"
assert len(current['packages']) == 6
for suffix, package in current['packages'].items():
    assert package['name'] == f"mdvu-{current['version']}-{suffix}"
    assert package['bytes'] > 0 and re.fullmatch('[0-9a-f]{64}', package['sha256'])
stable = json.loads((ROOT/'mdvu/data/release.json').read_text())
published = study['release']
assert published['version'] == study['version'] and re.fullmatch('[a-f0-9]{40}', published['commit'])
assert published['manifest'] == f"https://github.com/stpork/mdvu/releases/download/v{study['version']}/release-manifest.json"
assert published['macOSUniversalInstalledBytes'] > 0 and len(published['packages']) == 6
if stable['version'] == published['version']:
    assert {p['name']: (p['bytes'], p['sha256']) for p in published['packages']} == {
        p['url'].split('/')[-1]: (p['bytes'], p['sha256']) for p in stable['packages'].values()}
if stable['version'] == current['version']:
    assert {k: v['bytes'] for k, v in current['packages'].items()} == {k: v['bytes'] for k, v in stable['packages'].items()}
assert all(gallery_data[key] == gallery_study['macOS'][key] for key in ('binarySha256', 'coreSha256'))
assert study['catalogue']['count'] == len(gallery)
assert gallery_proof['fixtureSha256'] == study['catalogue']['fixtureSha256']
assert study['catalogue']['macOSVisible'] and study['catalogue']['macOSVisibleCases'] == sorted(gallery_ids)
assert current['catalogue']['macOSVisible'] and current['windows']['catalogueCount'] == current['catalogue']['count']
assert current['catalogue']['macOSVisibleCases'] == current['windows']['visibleCases']
assert set(current['windows']['visibleCases']) == gallery_ids - {'D116', 'D117', 'D118', 'D119'}
for chart, metric in [('diagram','mermaidTiming'), ('heavy','heavyTiming')]:
    for phase in ('cold','warm'):
        result = study['macOS'][metric][phase]
        observed = sorted(sample['readyMs'] for sample in result['samples'])
        assert len(observed) == (15 if chart == 'diagram' else 3)
        assert (result['minMs'], result['medianMs'], result['maxMs']) == (observed[0], observed[len(observed)//2], observed[-1])
        assert all((sample['cacheBefore'] == 0) == (phase == 'cold') for sample in result['samples'])
        assert study['macOS']['measurements'][chart][phase]['readyMs'] == result['samples'][0]['readyMs']
for key, phases in current['macOS']['measurements'].items():
    for phase, original in phases.items():
        row = study['macOS']['measurements'][key][phase]
        assert row['sourceSha256'] == original['sourceSha256'] and row['document'] == original['document']
        assert row['readyMs'] > 0 and row['verifiedEof'] and row['steps'] > 0
        assert all(0 < row[k] <= row['peakMiB'] for k in ('ramAt8sMiB', 'ramAfterEofMiB'))
assert current['windows']['zipBytes'] == current['packages']['windows-x86_64.zip']['bytes']
assert current['windows']['msiBytes'] == current['packages']['windows-x86_64.msi']['bytes']
assert re.fullmatch('[0-9a-f]{64}', current['windows']['binarySha256'])
for result in current['macOS']['mermaidTiming'].values():
    observed = sorted(sample['firstVisibleMs'] for sample in result['samples'])
    assert len(observed) == 3
    assert (result['minMs'], result['medianMs'], result['maxMs']) == tuple(observed)
    assert all(0 <= sample['previousFrameMs'] <= sample['firstVisibleMs'] for sample in result['samples'])
for phases in current['macOS']['measurements'].values():
    for row in phases.values():
        assert row['verifiedEof'] and 0 < row['ramAt8sMiB'] <= row['peakMiB']
        assert 0 < row['ramAfterEofMiB'] <= row['peakMiB']
print(f'PASS current study: {len(cells)}/192 verified single-document cells; 584 paired format outcomes')
