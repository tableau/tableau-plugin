"""
Coverage for preview_app.py: staging (stub injection, the workspace left
untouched), fixture loading, the no-browser path, and, when a headless browser
is available, the layout check against a deck that reproduces three published
failures (tests/fixtures/broken-deck).
"""

import json
import os
import shutil

import pytest

import preview_app

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(HERE))
DECK = os.path.join(SKILL, 'references', '2-discover', 'templates', 'briefing-deck', 'resources')
TOKENS = os.path.join(SKILL, 'references', '2-discover', 'design-tokens', 'tableau', 'tokens.css')
BROKEN = os.path.join(HERE, 'fixtures', 'broken-deck')
PACKAGE = 'Packages/com.tableau.mcp.preview-test'
PAGE = ('<!doctype html><html><head><meta charset="utf-8"></head><body>'
        '<script src="tableau.extensions.1.latest.min.js"></script><script src="app.js"></script></body></html>')

HAVE_BROWSER = preview_app.have_playwright() or preview_app.find_chrome() is not None
needs_browser = pytest.mark.skipif(not HAVE_BROWSER, reason='no Playwright and no local Chrome, Chromium, or Edge')


def make_workspace(tmp_path, page=PAGE, page_path='index.html', trex_url=None):
    workspace = tmp_path / 'ws'
    content = workspace / PACKAGE / 'content'
    (content / os.path.dirname(page_path)).mkdir(parents=True, exist_ok=True)
    (workspace / PACKAGE / 'extensions').mkdir(parents=True)
    (content / page_path).write_text(page)
    (content / 'app.js').write_text('// app')
    if trex_url:
        (workspace / PACKAGE / 'extensions' / 'data-app.trex').write_text(
            f'<manifest><source-location><url>{trex_url}</url></source-location></manifest>')
    return workspace


def make_deck(tmp_path, fixed=False):
    """A deck workspace from the real briefing-deck resources and the broken-deck fixture."""
    workspace = tmp_path / ('fixed' if fixed else 'broken')
    content = workspace / PACKAGE / 'content'
    content.mkdir(parents=True)
    for name in ('deck-stage.css', 'deck-stage.js', 'slide-layouts.css'):
        shutil.copy(os.path.join(DECK, name), content / name)
    shutil.copy(TOKENS, content / 'design-tokens.css')
    for name in ('index.html', 'styles.css'):
        shutil.copy(os.path.join(BROKEN, name), content / name)
    app = open(os.path.join(BROKEN, 'app.js'), encoding='utf-8').read()
    if fixed:
        app = app.replace('const FIXED = false;', 'const FIXED = true;', 1)
    (content / 'app.js').write_text(app, encoding='utf-8')
    (content / 'tableau.extensions.1.latest.min.js').write_text('// the real library; the preview removes it')
    return workspace


# ---- Staging -----------------------------------------------------------------

def test_instrument_swaps_the_extensions_library_for_the_stub():
    out, removed = preview_app.instrument(PAGE, 0)
    assert removed == 1
    assert 'tableau.extensions.1.latest.min.js' not in out
    head = out[:out.index('</head>')]
    assert head.index('__preview-config.js') < head.index('tableau-stub.js')
    assert out.index('layout-check.js') > out.index('app.js')
    assert 'LayoutCheck.autorun' in out


def test_instrument_points_at_the_content_root_from_a_nested_page():
    out, _ = preview_app.instrument(PAGE, 1)
    assert 'src="../tableau-stub.js"' in out
    assert 'src="../layout-check.js"' in out


def test_find_page_reads_the_trex_url(tmp_path):
    workspace = make_workspace(tmp_path, page_path='src/index.html', trex_url='./content/src/index.html')
    content = preview_app.find_content(str(workspace))
    assert preview_app.find_page(content) == 'src/index.html'


def test_stage_leaves_the_workspace_untouched(tmp_path):
    workspace = make_workspace(tmp_path)
    content = preview_app.find_content(str(workspace))
    before = (workspace / PACKAGE / 'content' / 'index.html').read_text()
    tmp, site, page_path, removed = preview_app.stage(content, 'index.html', {'fixtures': []})
    try:
        assert (workspace / PACKAGE / 'content' / 'index.html').read_text() == before
        assert sorted(os.listdir(workspace / PACKAGE / 'content')) == ['app.js', 'index.html']
        assert os.path.exists(os.path.join(site, 'tableau-stub.js'))
        assert 'tableau-stub.js' in open(page_path).read()
        assert removed == 1
    finally:
        shutil.rmtree(tmp)


# ---- Fixtures ----------------------------------------------------------------

def test_load_fixtures_accepts_a_raw_query_result(tmp_path):
    (tmp_path / 'a.json').write_text(json.dumps(
        {'datasource': 'Superstore', 'query': {'fields': [{'fieldCaption': 'Region'}]}, 'data': {'data': [{'Region': 'West'}]}}))
    fixtures = preview_app.load_fixtures(str(tmp_path))
    assert fixtures[0]['data'] == [{'Region': 'West'}]
    assert fixtures[0]['file'] == 'a.json'


def test_load_fixtures_rejects_a_fixture_without_a_query(tmp_path):
    (tmp_path / 'a.json').write_text(json.dumps({'data': []}))
    with pytest.raises(preview_app.PreviewError, match='"query"'):
        preview_app.load_fixtures(str(tmp_path))


def test_load_fixtures_needs_at_least_one(tmp_path):
    with pytest.raises(preview_app.PreviewError, match='No fixtures'):
        preview_app.load_fixtures(str(tmp_path))


# ---- No browser --------------------------------------------------------------

def test_no_browser_exits_2_and_points_at_the_manual_checklist(tmp_path, monkeypatch, capsys):
    workspace = make_workspace(tmp_path)
    monkeypatch.setattr(preview_app, 'have_playwright', lambda: False)
    monkeypatch.setattr(preview_app, 'find_chrome', lambda explicit=None: None)
    code = preview_app.main([str(workspace), '--fixtures', os.path.join(BROKEN, 'fixtures'), '--out', str(tmp_path / 'out')])
    assert code == 2
    assert 'verify-app.md' in capsys.readouterr().err


def test_missing_workspace_content_exits_2(tmp_path, capsys):
    code = preview_app.main([str(tmp_path), '--fixtures', os.path.join(BROKEN, 'fixtures')])
    assert code == 2
    assert 'Packages/*/content' in capsys.readouterr().err


# ---- Rendered (needs a browser) ----------------------------------------------

def types_by_text(report):
    found = {}
    for size in report['sizes']:
        for p in size['problems']:
            found.setdefault(p['type'], []).append(p['text'] + ' ' + p['detail'])
    return found


@needs_browser
def test_broken_deck_reports_each_failure(tmp_path):
    report = preview_app.preview(str(make_deck(tmp_path)), os.path.join(BROKEN, 'fixtures'), [(1400, 900)],
                                 str(tmp_path / 'out'), screenshots=False)
    found = types_by_text(report)
    overlaps = ' '.join(found.get('overlap', []))
    # 1. two-line category labels collide, and the negative value label sits on them
    assert '−$5,840' in overlaps
    assert 'Multifunction Devices' in overlaps
    # 2. a value label under a negative column covers an x-axis label
    assert '−$3,840' in overlaps and '50% off' in overlaps
    # 3. the text piece holds more than fits: it overflows and its last lines are cut off
    assert any('Point 9' in t for t in found.get('clipped', []))
    assert any('Point 1' in t for t in found.get('overflow', []))
    # and the title slide's headline runs past its two-line budget
    assert found.get('budget')
    # 4. the chart tooltip ignores the tokens: a browser sans and a 2px black border, over its mark
    styles = ' '.join(found.get('tooltip-style', []))
    assert '"helvetica" is not a token family' in styles
    assert 'border 2px' in styles
    assert found.get('tooltip-covers')
    assert report['errorCount'] == 0 and report['missingFixtureCount'] == 0


@needs_browser
def test_fixed_deck_is_clean_with_a_screenshot_per_slide(tmp_path):
    out = tmp_path / 'out'
    report = preview_app.preview(str(make_deck(tmp_path, fixed=True)), os.path.join(BROKEN, 'fixtures'),
                                 [(1400, 900), (1024, 768)], str(out))
    assert report['problemCount'] == 0, json.dumps([s['problems'] for s in report['sizes']], indent=1)
    assert report['errorCount'] == 0
    assert [s['charts'] for s in report['sizes'][0]['slides']] == [0, 1, 1]
    assert sorted(os.path.basename(p) for p in report['screenshots'])[:5] == [
        '1024x768-slide-1.png', '1024x768-slide-2-tooltip.png', '1024x768-slide-2.png',
        '1024x768-slide-3-tooltip.png', '1024x768-slide-3.png']
    assert all(os.path.getsize(p) > 0 for p in report['screenshots'])
    assert json.loads((out / 'report.json').read_text())['problemCount'] == 0


@needs_browser
def test_a_query_without_a_fixture_is_reported(tmp_path):
    fixtures = tmp_path / 'fixtures'
    fixtures.mkdir()
    shutil.copy(os.path.join(BROKEN, 'fixtures', 'profit-by-product.json'), fixtures)
    report = preview_app.preview(str(make_deck(tmp_path, fixed=True)), str(fixtures), [(1400, 900)],
                                 str(tmp_path / 'out'), screenshots=False)
    misses = report['sizes'][0]['missingFixtures']
    assert [m['fields'] for m in misses] == ['Discount | Profit']
    assert report['errorCount'] >= 1  # the app's unhandled rejection


@needs_browser
def test_a_chart_without_focusable_marks_is_reported(tmp_path):
    workspace = make_deck(tmp_path, fixed=True)
    app = workspace / PACKAGE / 'content' / 'app.js'
    app.write_text(app.read_text(encoding='utf-8').replace("mark.setAttribute('tabindex', '0');", '', 1), encoding='utf-8')
    report = preview_app.preview(str(workspace), os.path.join(BROKEN, 'fixtures'), [(1400, 900)],
                                 str(tmp_path / 'out'), screenshots=False)
    missing = [p for p in report['sizes'][0]['problems'] if p['type'] == 'tooltip-missing']
    assert len(missing) == 2 and all('no focusable mark' in p['detail'] for p in missing)


TABLE_PAGE = '''<!doctype html><html><head><meta charset="utf-8"><style>
  body {{ margin: 0; font: 13px sans-serif; }}
  [data-tableau-view] {{ width: 480px; height: 300px; }}
  .table-scroll {{ width: 100%; height: 100%; overflow: auto; }}
  table {{ border-collapse: collapse; min-width: 720px; }}
  th, td {{ padding: 4px 8px; white-space: nowrap; }}
  th {{ position: sticky; top: 0; background: #fff; }}
  .name {{ max-width: 120px; overflow: hidden; text-overflow: ellipsis; }}
  .num {{ text-align: right; }}
</style></head><body>
<section data-tableau-view="orders"{slide}><div class="table-scroll" tabindex="0" aria-label="Orders">
<table><thead><tr><th>Order</th><th>Customer</th><th class="num">Sales ($)</th><th>Ship date</th></tr></thead>
<tbody>{rows}</tbody></table></div></section>
<script src="tableau.extensions.1.latest.min.js"></script><script src="app.js"></script></body></html>'''


def table_page(slide=False):
    rows = ''.join(f'<tr><td>CA-{i:04d}</td><td class="name">A customer with a very long name {i}</td>'
                   f'<td class="num">{i * 13.5:,.2f}</td><td>2026-03-{i % 28 + 1:02d}</td></tr>' for i in range(60))
    return TABLE_PAGE.format(rows=rows, slide=' class="slide"' if slide else '')


@needs_browser
def test_a_scrolling_data_table_is_clean(tmp_path):
    workspace = make_workspace(tmp_path, page=table_page())
    report = preview_app.preview(str(workspace), os.path.join(BROKEN, 'fixtures'), [(1024, 768)],
                                 str(tmp_path / 'out'), screenshots=False)
    assert report['problemCount'] == 0, json.dumps(report['sizes'][0]['problems'], indent=1)


@needs_browser
def test_a_scrolling_data_table_on_a_slide_is_flagged(tmp_path):
    workspace = make_workspace(tmp_path, page=table_page(slide=True))
    report = preview_app.preview(str(workspace), os.path.join(BROKEN, 'fixtures'), [(1024, 768)],
                                 str(tmp_path / 'out'), screenshots=False)
    assert 'overflow' in types_by_text(report)
