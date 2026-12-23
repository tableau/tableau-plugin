#!/usr/bin/env python3
"""
Render a data-app workspace outside Tableau and check its layout, so the agent
can see the app before packaging (references/4-build/verify-app.md).

It copies the package's `content/` to a temp folder, swaps the Tableau
Extensions API for a stub that answers queries from saved fixtures
(preview/tableau-stub.js), adds the layout check (preview/layout-check.js), and
renders the page in a headless browser at each pane size. The workspace is
never modified.

Fixtures are the `query-datasource` results the app's queries return, one JSON
file each, kept in $WORK/fixtures/ and never packaged (aggregates only):
    {"datasource": "<caption>", "query": {"fields": [...], ...}, "data": [rows]}
The stub matches the app's queryAsync() call to the fixture with the same
query, else the same field captions.

Writes to --out (default: a new temp folder; the path is printed):
    report.json                    every problem, script error, and missing fixture, per size
    <size>-slide-<n>.png           one screenshot per slide, for a Slide Deck
    <size>-slide-<n>-tooltip.png   the slide with its first chart's tooltip showing
    <size>.png, <size>-tooltip.png one screenshot of the page (and its first chart
                                   tooltip), otherwise
Exit code: 0 when nothing was found, 1 when there are problems, errors, or
missing fixtures, 2 when it couldn't run (no browser, bad workspace).

Browser: Python Playwright if it is installed, else a local Chrome, Chromium,
or Edge run headless from the command line. With neither, it exits 2 and says
so; verify-app.md then falls back to its manual checklist.

Usage:
    python3 preview_app.py <workspaceDir> --fixtures <dir>
        [--size 1400x900 --size 1024x768] [--scenario data|empty|error]
        [--mode viewing|authoring] [--out <dir>] [--browser auto|playwright|chrome]
        [--chrome <path>] [--page <path inside content/>] [--budget-ms 15000]
"""

import argparse
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PREVIEW_DIR = os.path.join(HERE, 'preview')
STUB_JS = 'tableau-stub.js'
CHECK_JS = 'layout-check.js'
CONFIG_JS = '__preview-config.js'
RUN_JS = '__preview-run.js'
DEFAULT_SIZES = ('1400x900', '1024x768')
EXTENSIONS_LIB = re.compile(
    r'''<script\b[^>]*\bsrc\s*=\s*["'][^"']*tableau\.extensions[^"']*\.js[^"']*["'][^>]*>\s*</script\s*>''',
    re.IGNORECASE)
REPORT_TAG = re.compile(
    r'''<script[^>]*id=["']__layout_report["'][^>]*>(.*?)</script>''', re.IGNORECASE | re.DOTALL)
CHROME_CANDIDATES = (
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
)
CHROME_NAMES = ('google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'chrome', 'msedge',
                'microsoft-edge')


class PreviewError(Exception):
    """The preview couldn't run (exit 2)."""


def parse_size(text):
    m = re.fullmatch(r'\s*(\d{3,5})\s*[xX×]\s*(\d{3,5})\s*', text)
    if not m:
        raise argparse.ArgumentTypeError(f'size must look like 1400x900, not {text!r}')
    return int(m.group(1)), int(m.group(2))


def find_content(workspace):
    packages = sorted(glob.glob(os.path.join(workspace, 'Packages', '*', 'content')))
    if not packages:
        raise PreviewError(f'No Packages/*/content/ folder in {workspace}.')
    if len(packages) > 1:
        raise PreviewError('More than one Packages/*/content/ folder; this script previews one app at a time.')
    return packages[0]


def find_page(content, page=None):
    """The app's HTML page, relative to content/."""
    if page:
        if not os.path.isfile(os.path.join(content, page)):
            raise PreviewError(f'--page {page} is not a file under {content}.')
        return page.replace(os.sep, '/')
    package = os.path.dirname(content)
    for trex in sorted(glob.glob(os.path.join(package, 'extensions', '*.trex'))):
        with open(trex, encoding='utf-8', errors='replace') as f:
            for url in re.findall(r'<url>\s*([^<\s]+\.html?)\s*</url>', f.read()):
                rel = re.sub(r'^\./', '', url.split('?', 1)[0])
                rel = re.sub(r'^content/', '', rel)
                if os.path.isfile(os.path.join(content, rel)):
                    return rel
    for rel in ('index.html', 'src/index.html'):
        if os.path.isfile(os.path.join(content, rel)):
            return rel
    found = sorted(glob.glob(os.path.join(content, '**', 'index.html'), recursive=True))
    if found:
        return os.path.relpath(found[0], content).replace(os.sep, '/')
    raise PreviewError(f'No index.html under {content}; pass --page.')


def load_fixtures(folder):
    if not os.path.isdir(folder):
        raise PreviewError(f'Fixtures folder {folder} does not exist.')
    fixtures = []
    for path in sorted(glob.glob(os.path.join(folder, '*.json'))):
        with open(path, encoding='utf-8') as f:
            try:
                item = json.load(f)
            except json.JSONDecodeError as e:
                raise PreviewError(f'{path} is not valid JSON: {e}') from e
        items = item if isinstance(item, list) else [item]
        for fx in items:
            if not isinstance(fx, dict) or 'data' not in fx or not isinstance(fx.get('query'), dict):
                raise PreviewError(f'{path}: each fixture needs "query" (an object) and "data" (the rows).')
            if isinstance(fx['data'], dict) and 'data' in fx['data']:
                fx['data'] = fx['data']['data']  # a raw query-datasource result: {"data": [...]}
            fx.setdefault('file', os.path.basename(path))
            fixtures.append(fx)
    if not fixtures:
        raise PreviewError(f'No fixtures (*.json) in {folder}. Save each query-datasource result the app uses there.')
    return fixtures


def instrument(page_html, page_dir_depth):
    """Swap the Extensions API for the stub and add the layout check."""
    up = '../' * page_dir_depth
    head = (f'<script src="{up}{CONFIG_JS}"></script>\n'
            f'<script src="{up}{STUB_JS}"></script>\n')
    tail = (f'<script src="{up}{CHECK_JS}"></script>\n'
            f'<script src="{up}{RUN_JS}"></script>\n'
            '<script>window.addEventListener("load", function () {'
            ' LayoutCheck.autorun(window.__PREVIEW_RUN__); });</script>\n')
    out, n = EXTENSIONS_LIB.subn('', page_html)
    m = re.search(r'<head\b[^>]*>', out, re.IGNORECASE)
    out = out[:m.end()] + '\n' + head + out[m.end():] if m else head + out
    i = out.lower().rfind('</body>')
    out = out[:i] + tail + out[i:] if i >= 0 else out + tail
    return out, n


def stage(content, page, config):
    tmp = tempfile.mkdtemp(prefix='dataapp-preview-')
    site = os.path.join(tmp, 'content')
    shutil.copytree(content, site)
    for name in (STUB_JS, CHECK_JS):
        shutil.copy(os.path.join(PREVIEW_DIR, name), os.path.join(site, name))
    write_js(os.path.join(site, CONFIG_JS), '__PREVIEW__', config)
    write_js(os.path.join(site, RUN_JS), '__PREVIEW_RUN__', {})
    page_path = os.path.join(site, page)
    with open(page_path, encoding='utf-8') as f:
        text = f.read()
    text, removed = instrument(text, page.count('/'))
    with open(page_path, 'w', encoding='utf-8') as f:
        f.write(text)
    return tmp, site, page_path, removed


def write_js(path, name, value):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(f'window.{name} = {json.dumps(value)};\n')


def file_url(path):
    path = os.path.abspath(path).replace(os.sep, '/')
    return ('file://' if path.startswith('/') else 'file:///') + path


# ---- Browsers ----------------------------------------------------------------

def find_chrome(explicit=None):
    if explicit:
        if not os.path.exists(explicit):
            raise PreviewError(f'--chrome {explicit} does not exist.')
        return explicit
    for name in CHROME_NAMES:
        found = shutil.which(name)
        if found:
            return found
    for path in CHROME_CANDIDATES:
        if os.path.exists(path):
            return path
    return None


def have_playwright():
    try:
        import playwright.sync_api  # noqa: F401
        return True
    except ImportError:
        return False


class ChromeCli:
    """Headless Chrome from the command line: one run per check or screenshot."""

    name = 'chrome'

    def __init__(self, binary, budget_ms):
        self.binary = binary
        self.budget_ms = budget_ms
        self.profile = tempfile.mkdtemp(prefix='dataapp-preview-profile-')

    def _run(self, url, size, extra):
        cmd = [self.binary, '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
               '--hide-scrollbars', '--force-prefers-reduced-motion', '--allow-file-access-from-files',
               f'--user-data-dir={self.profile}', f'--window-size={size[0]},{size[1]}',
               f'--virtual-time-budget={self.budget_ms}', *extra, url]
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=self.budget_ms / 1000 + 60)
        except subprocess.TimeoutExpired as e:
            raise PreviewError(f'Chrome did not finish within {self.budget_ms / 1000 + 60:.0f}s.') from e

    def check(self, url, size):
        result = self._run(url, size, ['--dump-dom'])
        m = REPORT_TAG.search(result.stdout or '')
        if not m:
            raise PreviewError('The page never finished the layout check. Chrome said: '
                               + ((result.stderr or '').strip().splitlines() or ['nothing'])[-1])
        return json.loads(html.unescape(m.group(1)))

    def screenshot(self, url, size, path):
        self._run(url, size, [f'--screenshot={path}'])
        return os.path.exists(path)

    def close(self):
        shutil.rmtree(self.profile, ignore_errors=True)


class PlaywrightBrowser:
    name = 'playwright'

    def __init__(self, budget_ms):
        from playwright.sync_api import sync_playwright
        self.budget_ms = budget_ms
        self._pw = sync_playwright().start()
        last = None
        for kwargs in ({}, {'channel': 'chrome'}, {'channel': 'msedge'}):
            try:
                self._browser = self._pw.chromium.launch(**kwargs)
                break
            except Exception as e:  # browser binary missing for this channel
                last = e
        else:
            self._pw.stop()
            raise PreviewError(f'Playwright is installed but could not start a browser: {last}')
        self._page = None

    def check(self, url, size):
        page = self._browser.new_page(viewport={'width': size[0], 'height': size[1]}, reduced_motion='reduce')
        page.goto(url)
        page.wait_for_function('document.documentElement.getAttribute("data-layout-report") === "done"',
                               timeout=self.budget_ms)
        report = page.evaluate('window.__LAYOUT_REPORT__')
        self._page = page
        return report

    def screenshot(self, url, size, path):
        page = self._browser.new_page(viewport={'width': size[0], 'height': size[1]}, reduced_motion='reduce')
        page.goto(url)
        page.wait_for_function('document.documentElement.getAttribute("data-layout-report") === "done"',
                               timeout=self.budget_ms)
        page.screenshot(path=path)
        page.close()
        return True

    def close(self):
        self._browser.close()
        self._pw.stop()


def open_browser(choice, chrome_path, budget_ms):
    if choice in ('auto', 'playwright') and have_playwright():
        try:
            return PlaywrightBrowser(budget_ms)
        except PreviewError:
            if choice == 'playwright':
                raise
    elif choice == 'playwright':
        raise PreviewError('Playwright is not installed (pip install playwright).')
    binary = find_chrome(chrome_path)
    if binary:
        return ChromeCli(binary, budget_ms)
    raise PreviewError('No browser: install Python Playwright, or Chrome, Chromium, or Edge (or pass --chrome). '
                       'Fall back to the manual checklist in verify-app.md.')


# ---- Run ---------------------------------------------------------------------

def shoot(b, site, url, size, path, run, report):
    write_js(os.path.join(site, RUN_JS), '__PREVIEW_RUN__', run)
    if b.screenshot(url, size, path):
        report['screenshots'].append(path)


def preview(workspace, fixtures_dir, sizes, out_dir, scenario='data', mode='viewing', browser='auto',
            chrome_path=None, page=None, budget_ms=15000, screenshots=True):
    workspace = os.path.abspath(workspace)
    content = find_content(workspace)
    page = find_page(content, page)
    fixtures = load_fixtures(fixtures_dir)
    config = {'fixtures': fixtures, 'mode': mode, 'scenario': scenario}
    tmp, site, page_path, removed = stage(content, page, config)
    url = file_url(page_path)
    os.makedirs(out_dir, exist_ok=True)
    b = open_browser(browser, chrome_path, budget_ms)
    report = {'workspace': workspace, 'page': page, 'scenario': scenario, 'mode': mode, 'browser': b.name,
              'extensionsLibraryReplaced': bool(removed), 'sizes': [], 'screenshots': []}
    try:
        for size in sizes:
            label = f'{size[0]}x{size[1]}'
            write_js(os.path.join(site, RUN_JS), '__PREVIEW_RUN__', {})
            result = b.check(url, size)
            result['size'] = label
            report['sizes'].append(result)
            if not screenshots:
                continue
            slides = result.get('slides') or []
            if result.get('deck') and slides:
                for s in slides:
                    shoot(b, site, url, size, os.path.join(out_dir, f'{label}-slide-{s["index"]}.png'),
                          {'goTo': s['index']}, report)
                    if s.get('charts'):
                        shoot(b, site, url, size, os.path.join(out_dir, f'{label}-slide-{s["index"]}-tooltip.png'),
                              {'goTo': s['index'], 'tooltip': True}, report)
            else:
                shoot(b, site, url, size, os.path.join(out_dir, f'{label}.png'), {}, report)
                if result.get('charts'):
                    shoot(b, site, url, size, os.path.join(out_dir, f'{label}-tooltip.png'), {'tooltip': True}, report)
    finally:
        b.close()
        shutil.rmtree(tmp, ignore_errors=True)
    report['problemCount'] = sum(len(s.get('problems') or []) for s in report['sizes'])
    report['errorCount'] = sum(len(s.get('errors') or []) for s in report['sizes'])
    report['missingFixtureCount'] = sum(len(s.get('missingFixtures') or []) for s in report['sizes'])
    with open(os.path.join(out_dir, 'report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2)
    return report


def summarize(report, out_dir):
    lines = [f'Preview of {report["page"]} ({report["scenario"]}, {report["browser"]}): {out_dir}']
    if not report['extensionsLibraryReplaced']:
        lines.append('  note: no tableau.extensions script tag found; the stub was added first in <head>.')
    for s in report['sizes']:
        probs, errs, miss = s.get('problems') or [], s.get('errors') or [], s.get('missingFixtures') or []
        lines.append(f'  {s["size"]}: {len(probs)} problem(s), {len(errs)} script error(s), '
                     f'{len(miss)} missing fixture(s)')
        for p in probs[:40]:
            lines.append(f'    [{p["type"]}] {p["view"]}: {p["target"]} "{p["text"]}" ({p["detail"]})')
        if len(probs) > 40:
            lines.append(f'    ... {len(probs) - 40} more in report.json')
        for e in errs[:10]:
            lines.append(f'    [error] {e.splitlines()[0] if e else e}')
        for m in miss[:10]:
            lines.append(f'    [missing fixture] {m["datasource"]}: {m["fields"]}')
    if report['screenshots']:
        lines.append(f'  {len(report["screenshots"])} screenshot(s) to inspect, starting with {report["screenshots"][0]}')
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('workspace')
    ap.add_argument('--fixtures', required=True, help='folder of saved query-datasource results (*.json)')
    ap.add_argument('--size', action='append', type=parse_size, help='pane size, e.g. 1400x900 (repeatable)')
    ap.add_argument('--scenario', choices=('data', 'empty', 'error'), default='data')
    ap.add_argument('--mode', choices=('viewing', 'authoring'), default='viewing')
    ap.add_argument('--out', help='output folder (default: a new temp folder)')
    ap.add_argument('--browser', choices=('auto', 'playwright', 'chrome'), default='auto')
    ap.add_argument('--chrome', help='path to a Chrome, Chromium, or Edge binary')
    ap.add_argument('--page', help='the app page, relative to content/ (default: from the .trex, else index.html)')
    ap.add_argument('--budget-ms', type=int, default=15000, help='how long the page may take to render')
    ap.add_argument('--no-screenshots', action='store_true')
    args = ap.parse_args(argv)
    sizes = args.size or [parse_size(s) for s in DEFAULT_SIZES]
    out_dir = os.path.abspath(args.out or tempfile.mkdtemp(prefix='dataapp-preview-out-'))
    try:
        report = preview(args.workspace, args.fixtures, sizes, out_dir, scenario=args.scenario, mode=args.mode,
                         browser=args.browser, chrome_path=args.chrome, page=args.page, budget_ms=args.budget_ms,
                         screenshots=not args.no_screenshots)
    except PreviewError as e:
        print(f'✗ {e}', file=sys.stderr)
        return 2
    print(summarize(report, out_dir))
    found = report['problemCount'] + report['errorCount'] + report['missingFixtureCount']
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
