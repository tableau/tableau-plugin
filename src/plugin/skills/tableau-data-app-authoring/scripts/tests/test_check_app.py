"""
Regression coverage for check_app.mjs's CLI contract (stdout, exit code), invoked via subprocess the way
SKILL.md runs it, against a stub of the vendored library.
"""

import json
import os
import shutil
import subprocess

import pytest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'check_app.mjs')
NODE = shutil.which('node')
pytestmark = pytest.mark.skipif(NODE is None, reason='node is not installed')

STUB_LIBRARY = """
export function checkManifest(manifest) {
  if (manifest.broken) throw Object.assign(new Error('bad manifest'), { code: 'INVALID_MANIFEST' });
}
export function checkStateValue(decl, value) {
  return decl.domain && !decl.domain.includes(value) ? `${JSON.stringify(value)} is not one of the declared members` : undefined;
}
"""

MANIFEST = {
    'datasources': [{'id': 'superstore'}],
    'state': {'metric': {'dataType': 'STRING', 'domain': ['Sales', 'Profit']}, 'hoveredState': {'dataType': 'STRING'}},
    'queries': [{'id': 'byState'}, {'id': 'tip'}],
    'views': [{'id': 'map', 'queries': ['byState'], 'onDemand': ['tip']}],
}


def make_workspace(tmp_path, app_js, manifest=MANIFEST):
    workspace = tmp_path / 'Demo'
    src = workspace / 'Packages' / 'com.example.demo' / 'content' / 'src'
    src.mkdir(parents=True)
    (src.parent / 'app-manifest.json').write_text(json.dumps(manifest))
    libs = src.parent / 'libs'
    libs.mkdir()
    (libs / 'data-app.js').write_text(STUB_LIBRARY)
    (libs / 'data-app-tableau.js').write_text('export const hbiDialect = {};')
    (src / 'app.js').write_text(app_js)
    return workspace


def run_check(workspace):
    return subprocess.run([NODE, SCRIPT, str(workspace)], capture_output=True, text=True)


def test_passes_an_app_that_matches_its_manifest(tmp_path):
    app = """
import { createDataApp } from '../libs/data-app-tableau.js';
const app = await createDataApp();
app.view('map').render(({ byState }) => draw(byState.data), { onError: show });
await app.query('tip').run({ overrides: { hoveredState: 'Ohio' } });
app.state.set({ metric: 'Profit' });
app.state.set({ metric: picked });
await app.datasource('superstore').metadata();
app.reportReadyWhenSettled();
"""
    result = run_check(make_workspace(tmp_path, app))
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip() == 'ok: the app code matches app-manifest.json'


def test_reports_each_mismatch_with_its_location(tmp_path):
    app = """const data = await createDataApp();
function drawMap({ byState, tip }) {}
data.view('mpa').render(() => {});
const map = data.view('map');
map.render(drawMap);
data.query('byStat').subscribe(() => {});
data.query('tip').run({ overrides: { hoverState: 'Ohio' } });
data.state.transaction((tx) => tx.set({ metric: 'Proft' }));
data.datasource('superstor').metadata();
data.ready();
"""
    result = run_check(make_workspace(tmp_path, app))
    assert result.returncode == 1
    where = [line.split(' ', 1)[0].rsplit('/', 1)[1] for line in result.stdout.splitlines()]
    assert where == ['app.js:2:29', 'app.js:3:11', 'app.js:6:12', 'app.js:7:38', 'app.js:8:49', 'app.js:9:17']
    assert 'is onDemand, so run it with app.query("tip").run()' in result.stdout
    assert 'view "mpa" isn\'t declared' in result.stdout
    assert 'query "byStat" isn\'t declared' in result.stdout
    assert 'state key "hoverState" isn\'t declared' in result.stdout
    assert 'state key "metric": "Proft" is not one of the declared members' in result.stdout
    assert 'datasource "superstor" isn\'t declared' in result.stdout


def test_rejects_undeclared_state_keys_and_checks_key_handles(tmp_path):
    app = """app.state.set({ scratch: 1 });
app.state.unset('scratch');
app.state.key('metirc');
const metric = app.state.key('metric');
metric.set('Proft');
app.state.key('metric').set('Profit');
app.ready();
"""
    result = run_check(make_workspace(tmp_path, app))
    assert result.returncode == 1
    where = [line.split(' ', 1)[0].rsplit('/', 1)[1] for line in result.stdout.splitlines()]
    assert where == ['app.js:1:17', 'app.js:2:17', 'app.js:3:15', 'app.js:5:12']
    assert 'warning' not in result.stdout
    assert 'state key "metirc" isn\'t declared' in result.stdout
    assert 'state key "metric": "Proft" is not one of the declared members' in result.stdout


def test_ignores_other_objects_and_vendored_files(tmp_path):
    workspace = make_workspace(tmp_path, "db.query('anything').run();\nother.view('nope').render();\n")
    assert run_check(workspace).returncode == 0


def test_fails_on_a_syntax_error_or_a_bad_manifest(tmp_path):
    result = run_check(make_workspace(tmp_path, 'app.view(\n'))
    assert result.returncode == 1
    assert 'syntax error' in result.stdout
    broken = run_check(make_workspace(tmp_path / 'b', '', {**MANIFEST, 'broken': True}))
    assert broken.returncode == 1
    assert 'INVALID_MANIFEST: bad manifest' in broken.stderr


def test_fails_when_an_app_never_signals_ready(tmp_path):
    app = "import { createDataApp } from '../libs/data-app-tableau.js';\nconst app = await createDataApp();\napp.view('map').render(() => {});\n"
    result = run_check(make_workspace(tmp_path, app))
    assert result.returncode == 1
    assert result.stdout.startswith('Packages/com.example.demo/content/src/app.js:1:1 error the app never signals ready')


def test_skips_the_ready_check_for_code_that_does_not_use_the_library(tmp_path):
    assert run_check(make_workspace(tmp_path, "dataSource.queryAsync(q);\n")).returncode == 0


def test_rejects_subscribe_domain_on_a_key_without_a_member_domain(tmp_path):
    manifest = {
        **MANIFEST,
        'state': {
            'region': {'dataType': 'STRING', 'cardinality': 'list', 'domain': {'fromQuery': {'query': 'byState', 'field': 'Region'}}},
            'metric': {'dataType': 'STRING', 'domain': {'members': ['Sales', 'Profit']}},
            'topN': {'dataType': 'INTEGER', 'domain': {'min': 1, 'max': 50}},
        },
    }
    app = """const app = await createDataApp();
app.state.key('region').subscribeDomain(draw);
const metric = app.state.key('metric');
metric.subscribeDomain(draw);
app.state.key('topN').subscribeDomain(draw);
app.ready();
"""
    result = run_check(make_workspace(tmp_path, app, manifest))
    assert result.returncode == 1
    lines = result.stdout.splitlines()
    assert len(lines) == 1, result.stdout
    assert 'app.js:5:23 error state key "topN" has no members or fromQuery domain' in lines[0]


def test_warns_about_state_writes_in_continuous_event_handlers(tmp_path):
    manifest = {**MANIFEST, 'state': {'topN': {'dataType': 'INTEGER'}}}
    app = """const app = await createDataApp();
slider.addEventListener('input', () => app.state.set({ topN: 5 }));
function onMove() { app.state.key('topN').set(6); }
canvas.onpointermove = onMove;
brush.on('brush', () => app.state.unset('topN'));
slider.addEventListener('change', () => app.state.set({ topN: 7 }));
const drag = app.state.gesture();
slider.oninput = () => drag.set({ topN: 8 });
app.ready();
"""
    result = run_check(make_workspace(tmp_path, app, manifest))
    assert result.returncode == 0, result.stdout
    lines = result.stdout.splitlines()
    assert [line.split(' warning ')[0].split(':', 1)[1] for line in lines] == ['2:50', '3:43', '5:35'], result.stdout
    assert 'state set in a "input" handler commits a revision and an undo step per event; use app.state.gesture()' in lines[0]
    assert '"pointermove" handler' in lines[1]
    assert 'state unset in a "brush" handler' in lines[2]


def test_warns_about_minified_libraries_in_src_without_parsing_them(tmp_path):
    workspace = make_workspace(tmp_path, "const app = await createDataApp();\napp.ready();\n")
    src = workspace / 'Packages' / 'com.example.demo' / 'content' / 'src'
    (src / 'd3.v7.min.js').write_text('this is not javascript (')
    (src.parent / 'libs' / 'chart.min.js').write_text('this is not javascript (')
    result = run_check(workspace)
    assert result.returncode == 0, result.stdout
    assert result.stdout.splitlines() == [
        'Packages/com.example.demo/content/src/d3.v7.min.js:1:1 warning looks like a third-party library; move it to content/libs/ (not checked)'
    ]


def test_sorts_findings_by_file_then_line(tmp_path):
    workspace = make_workspace(tmp_path, "app.view('b2').render(() => {});\napp.view('b3').render(() => {});\napp.ready();\n")
    src = workspace / 'Packages' / 'com.example.demo' / 'content' / 'src'
    (src / 'aaa.js').write_text("\n\napp.view('a3').render(() => {});\napp.view('a4').render(() => {});\n")
    result = run_check(workspace)
    assert result.returncode == 1
    where = [line.split(' ', 1)[0].rsplit('/', 1)[1] for line in result.stdout.splitlines()]
    assert where == ['aaa.js:3:10', 'aaa.js:4:10', 'app.js:1:10', 'app.js:2:10']


def test_explain_queries_rejects_an_unknown_query_id(tmp_path):
    workspace = make_workspace(tmp_path, '')
    script = os.path.join(os.path.dirname(SCRIPT), 'explain_queries.mjs')
    result = subprocess.run([NODE, script, str(workspace), '--query', 'byStat'], capture_output=True, text=True)
    assert result.returncode == 1
    assert "--query byStat isn't declared in app-manifest.json (declared: byState, tip)" in result.stderr


TWB = """<?xml version='1.0' encoding='utf-8' ?>
<workbook>
  <datasources>
    <datasource caption='Superstore &amp; Co' inline='true' name='sqlproxy.abc123' version='18.1'>
    </datasource>
  </datasources>
</workbook>
"""

READY_APP = """
const app = await createDataApp();
app.reportReadyWhenSettled();
"""


def make_wired_workspace(tmp_path, datasource_id):
    manifest = dict(MANIFEST, datasources=[{'id': 'superstore', 'datasourceId': datasource_id}])
    workspace = make_workspace(tmp_path, READY_APP, manifest)
    (workspace / 'Demo.twb').write_text(TWB)
    return workspace


def test_accepts_a_datasource_id_that_names_a_wired_datasource(tmp_path):
    result = run_check(make_wired_workspace(tmp_path, 'sqlproxy.abc123'))
    assert result.returncode == 0, result.stdout + result.stderr


def test_rejects_a_caption_as_datasource_id_and_names_the_datasource(tmp_path):
    result = run_check(make_wired_workspace(tmp_path, 'Superstore & Co'))
    assert result.returncode == 1
    assert 'Packages/com.example.demo/content/app-manifest.json:1:1 error' in result.stdout
    assert 'use its name "sqlproxy.abc123"' in result.stdout


def test_rejects_an_unknown_datasource_id_and_lists_the_names(tmp_path):
    result = run_check(make_wired_workspace(tmp_path, 'sqlproxy.nope'))
    assert result.returncode == 1
    assert '(names in Demo.twb: sqlproxy.abc123)' in result.stdout
