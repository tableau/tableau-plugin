#!/usr/bin/env python3
"""
Tests for the tableau-data-app-build-record skill in the Tableau plugin.

Standard library only (the render tests also use Jinja2 and PyYAML from build/requirements.txt
and skip themselves when those are missing). No network, no Tableau connection, no files written
outside a temporary folder (or the folder you pass to --make-fixture). Every fixture is synthetic.

  python3 -m pytest src/plugin/skills/tableau-data-app-build-record/scripts/tests
  python3 src/plugin/skills/tableau-data-app-build-record/scripts/tests/test_build_record.py -v
  python3 .../test_build_record.py --make-fixture DIR     write the synthetic smoke-test files to DIR

On Windows use "py -3" instead of "python3". Exit code 0 means every test passed.
"""

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(os.path.dirname(HERE))              # .../skills/tableau-data-app-build-record
REPO = os.path.abspath(os.path.join(SKILL_DIR, '..', '..', '..', '..'))  # the tableau-plugin checkout
SKILL_NAME = 'tableau-data-app-build-record'
APP = 'Test Data App'
PKG = 'com.tableau.mcp.test-data-app'
FAKE_KEY = 'sk-' + 'TESTKEY' * 4            # matches the provider-key pattern; not a real key
FAKE_PASSWORD = 'hunter2' + 'secretvalue'    # a credential attribute value that must never appear
FAKE_PARAM_MEMBER = 'Pat Example Person'     # a parameter member that must never appear


def scripts():
    base = os.path.join(SKILL_DIR, 'scripts')
    return os.path.join(base, 'extract_twb_metadata.py'), os.path.join(base, 'record_tool.py')


def run(script, *args, cwd=None, timeout=60):
    """Run a script the way the skill does: python -I, from an unrelated working folder."""
    proc = subprocess.run([sys.executable, '-I', script] + [str(a) for a in args], cwd=cwd or tempfile.gettempdir(),
                          capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return proc.returncode, proc.stdout, proc.stderr


# ---------------------------------------------------------------- synthetic fixtures

def twb_xml(extra_query='', whitespace=''):
    return f"""<?xml version='1.0' encoding='utf-8' ?>
<workbook version='18.1' source-build='2025.1.0'>{whitespace}
  <datasources>
    <datasource hasconnection='false' inline='true' name='Parameters' version='18.1'>
      <column caption='Region Choice' datatype='string' name='[Parameter 1]' param-domain-type='list' role='measure' type='nominal' value='&quot;{FAKE_PARAM_MEMBER}&quot;'>
        <calculation class='tableau' formula='&quot;{FAKE_PARAM_MEMBER}&quot;' />
        <members>
          <member value='&quot;East&quot;' />
          <member value='&quot;West&quot;' />
          <member value='&quot;{FAKE_PARAM_MEMBER}&quot;' />
        </members>
      </column>
    </datasource>
    <datasource caption='Sales Published' inline='true' name='sqlproxy.0abc' version='18.1'>
      <repository-location id='SalesPublished' path='/t/testsite/datasources' revision='1.0' site='testsite' />
      <connection channel='https' class='sqlproxy' dbname='SalesPublished' port='443' server='tableau.internal.test' username='' />
      <column caption='Region' datatype='string' name='[Region]' role='dimension' type='nominal' />
      <column caption='Sales' datatype='real' name='[Sales]' role='measure' type='quantitative' />
      <column caption='Profit' datatype='real' name='[Profit]' role='measure' type='quantitative' />
      <column caption='Order Date' datatype='date' name='[Order Date]' role='dimension' type='ordinal' />
      <column caption='Customer Email' datatype='string' name='[Customer Email]' role='dimension' type='nominal' />
      <column caption='Profit Ratio' datatype='real' name='[Calculation_1]' role='measure' type='quantitative'>
        <calculation class='tableau' formula='SUM([Profit]) / SUM([Sales])' />
      </column>
    </datasource>
    <datasource caption='Targets' inline='true' name='federated.1xyz' version='18.1'>
      <connection class='federated'>
        <named-connections>
          <named-connection caption='targets' name='textscan.1'>
            <connection class='textscan' directory='Data/Datasources' filename='targets.csv' password='{FAKE_PASSWORD}' />
          </named-connection>
        </named-connections>
      </connection>
      <column caption='Region' datatype='string' name='[Region]' role='dimension' type='nominal' />
      <column caption='Target' datatype='integer' name='[Target]' role='measure' type='quantitative' />
    </datasource>
  </datasources>
  <worksheets>
    <worksheet name='Data App'>
      <table>
        <view>
          <datasource-dependencies datasource='sqlproxy.0abc'>
            <column caption='Order Date' datatype='date' name='[Order Date]' role='dimension' type='ordinal' />
          </datasource-dependencies>
        </view>
      </table>
    </worksheet>
  </worksheets>
</workbook>
"""


def app_js(extra_query='', filters=''):
    return f"""// An example from the scaffold: fieldCaption: 'Commented Field' must not count.
const F = {{ region: 'Region', sales: 'Sales' }};
function dim(c) {{ return {{ fieldCaption: c }}; }}
function calc(alias, formula) {{ return {{ fieldCaption: alias, calculation: formula }}; }}
async function load(worksheet) {{
  const chosen = pickField();
  const fields = [
    dim(F.region),
    {{ fieldCaption: F.sales, function: 'SUM' }},
    {{ fieldCaption: 'Target' }},
    {{ fieldCaption: 'Ghost Field' }}{extra_query}
  ];
  const margin = {{ fieldCaption: 'Margin', calculation: 'SUM([Profit]) / SUM([Sales])' }};
  const big = calc('Big Orders', 'IF [Region] = "West" THEN "Big" ELSE "Small" END');
  const built = {{ fieldCaption: 'Built Later', calculation: 'SUM(' + pick() + ')' }};
  const dynamic = {{ fieldCaption: chosen }};
  const filters = [{filters}];
  return worksheet.queryAsync({{ fields: fields.concat([margin, big, built, dynamic]), filters }});
}}
"""


def package_files(extra_query='', filters='', whitespace='', secret=False, record=None):
    files = {
        f'{APP}.twb': twb_xml(whitespace=whitespace),
        f'Packages/{PKG}/manifest.json': json.dumps({'id': PKG, 'name': APP, 'version': '1.0.0',
                                                     'requestedOrigins': 'https://cdn.example.org'}),
        f'Packages/{PKG}/extensions/data-app.trex':
            "<?xml version='1.0'?><manifest><dashboard-extension id='x'><author name='Builder' "
            "email='builder@corp.test' /></dashboard-extension></manifest>",
        f'Packages/{PKG}/content/index.html': '<!doctype html><html><body><div id="app"></div>'
                                               '<script src="src/app.js"></script></body></html>',
        f'Packages/{PKG}/content/src/app.js': app_js(extra_query, filters),
        f'Packages/{PKG}/content/src/styles.css': 'body { margin: 0; }',
        f'Packages/{PKG}/content/src/tableau.extensions.1.latest.min.js': '/* vendored */',
        'Data/Datasources/targets.csv': 'Region,Target,Owner Email\nEast,100,a@example.com\nWest,120,b@example.com\n',
        'Resources/README.md': '# Resources\n\nApp docs live here; business preferences live in Agent/.\n',
        'Resources/Agent/BusinessPreferences.md': '---\nformat: one H1 heading per preference; no secrets\n---\n',
    }
    if secret:
        files[f'Packages/{PKG}/content/src/config.js'] = f'const apiKey = "{FAKE_KEY}";\n'
    if record:
        files.update(record)
    return files


def write_twbx(path, files, extra_entries=()):
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(name, text)
        for name, text in extra_entries:
            z.writestr(name, text)
    return path


def write_workspace(folder, files):
    for name, text in files.items():
        full = os.path.join(folder, *name.split('/'))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8', newline='\n') as handle:
            handle.write(text)
    return folder


def metadata_published(total=40, sales_type='INTEGER'):
    return {
        'datasourceType': 'published',
        'datasourceModel': {'logicalTables': [{'logicalTableId': 't1', 'caption': 'Orders'}]},
        'fieldGroups': [{'logicalTableId': 't1', 'fields': [
            {'name': 'Region', 'fieldName': 'Region', 'dataType': 'STRING', 'role': 'DIMENSION'},
            {'name': 'Sales', 'fieldName': 'Sales', 'dataType': sales_type, 'role': 'MEASURE'}]}],
        'parameters': [{'name': 'Region Choice', 'value': FAKE_PARAM_MEMBER, 'members': [{'value': FAKE_PARAM_MEMBER}]}],
        'mcp': {'resultInfo': {'totalFields': total, 'matchedFields': 2,
                               'unknownFieldNames': ['Order Date', 'Profit Ratio']}},
    }


def metadata_embedded():
    return {
        'datasourceType': 'embedded',
        'datasourceModel': {'logicalTables': [{'logicalTableId': 'a', 'caption': 'targets.csv'}]},
        'fieldGroups': [{'logicalTableId': 'a', 'fields': [
            {'name': 'Region', 'fieldName': 'Region', 'dataType': 'STRING'},
            {'name': 'Target', 'fieldName': 'Target', 'dataType': 'REAL'}]}],
        'mcp': {'resultInfo': {'totalFields': 3, 'matchedFields': 2, 'unknownFieldNames': []}},
    }


TRANSCRIPT = """User: Build a data app that compares sales to targets by region for the regional sales managers.
Assistant: I will wire Sales Published and the targets file.
User: Use a bar chart with a target line. My email is someone@corp.test and the token is Bearer abcdefghijklmnop1234567890
"""


def make_fixture(folder):
    os.makedirs(folder, exist_ok=True)
    workspace = write_workspace(os.path.join(folder, APP), package_files())
    write_twbx(os.path.join(folder, f'{APP}.twbx'), package_files())
    with open(os.path.join(folder, 'transcript.txt'), 'w', encoding='utf-8') as handle:
        handle.write(TRANSCRIPT)
    with open(os.path.join(folder, 'metadata-sales-published.json'), 'w', encoding='utf-8') as handle:
        json.dump(metadata_published(), handle, indent=2)
    with open(os.path.join(folder, 'metadata-targets-embedded.json'), 'w', encoding='utf-8') as handle:
        json.dump(metadata_embedded(), handle, indent=2)
    return workspace


# ---------------------------------------------------------------- base

class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='dabr-test-')
        self.extractor, self.tool = scripts()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def path(self, *parts):
        return os.path.join(self.tmp, *parts)

    def extract(self, source, name='xml.json'):
        out = self.path(name)
        code, _, err = run(self.extractor, 'twb', source, '--out', out)
        self.assertEqual(code, 0, err)
        with open(out, encoding='utf-8') as handle:
            return json.load(handle), out

    def tool_ok(self, *args):
        code, out, err = run(self.tool, *args)
        self.assertEqual(code, 0, f'{args[0]} failed: {err}{out}')
        return out

    def load(self, path):
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)

    def text(self, path):
        with open(path, encoding='utf-8') as handle:
            return handle.read()

    def write(self, name, content):
        path = self.path(name)
        with open(path, 'w', encoding='utf-8') as handle:
            handle.write(content if isinstance(content, str) else json.dumps(content, indent=2))
        return path

    def new_record(self, files=None, direction='Build a sales versus target app for regional managers.'):
        twbx = write_twbx(self.path('app.twbx'), files or package_files())
        _, xml = self.extract(twbx)
        rec = self.path('record.json')
        self.tool_ok('init', '--record', rec, '--app', APP, '--extract', xml,
                     '--direction-file', self.write('d1.txt', direction),
                     '--decision', 'Bar chart with a target line|easier to compare|from-transcript')
        return rec, xml


# ---------------------------------------------------------------- package structure

def frontmatter(path):
    text = open(path, encoding='utf-8').read().replace('\r\n', '\n')
    m = re.match(r'^---\n(.*?)\n---\n', text, re.S)
    if not m:
        return None, text
    fields = {}
    for line in m.group(1).splitlines():
        k, _, v = line.partition(':')
        fields[k.strip()] = v.strip().strip('"')
    return fields, text


SKILL_TEMPLATE = os.path.join(SKILL_DIR, 'SKILL.md.j2')


def source_file(rel):
    """A payload file as authored: the plain file, or its .j2 template."""
    for candidate in (rel, rel + '.j2'):
        full = os.path.join(SKILL_DIR, candidate)
        if os.path.isfile(full):
            return full
    return None


def render(path, platform):
    """Render a template with a platform's vars.yaml the way build/build.py does, or skip."""
    try:
        import yaml
        from jinja2 import Environment, StrictUndefined
    except ImportError:
        raise unittest.SkipTest('Jinja2 and PyYAML are needed (pip install -r build/requirements.txt)')
    vars_path = os.path.join(REPO, 'platforms', platform, 'vars.yaml')
    if not os.path.isfile(vars_path):
        raise unittest.SkipTest(f'{vars_path} not found (run from a tableau-plugin checkout)')
    variables = yaml.safe_load(open(vars_path, encoding='utf-8').read()) or {}
    variables.setdefault('platform', platform)
    variables['shipped_skills'] = sorted(os.listdir(os.path.dirname(SKILL_DIR)))
    env = Environment(undefined=StrictUndefined, autoescape=False, keep_trailing_newline=True,
                      trim_blocks=True, lstrip_blocks=True)
    return env.from_string(open(path, encoding='utf-8').read()).render(**variables)


class TestPackageStructure(unittest.TestCase):
    def test_frontmatter(self):
        fields, text = frontmatter(SKILL_TEMPLATE)
        self.assertIsNotNone(fields, 'SKILL.md.j2 has no frontmatter')
        self.assertEqual(set(fields), {'name', 'description'}, 'frontmatter holds only name and description')
        self.assertEqual(fields['name'], SKILL_NAME)
        self.assertEqual(os.path.basename(SKILL_DIR), SKILL_NAME, 'the folder name equals the skill name')
        self.assertRegex(fields['name'], r'^[a-z0-9-]{1,64}$')
        self.assertLessEqual(len(fields['description']), 1024)
        self.assertIn('Do NOT use for', fields['description'])
        self.assertNotRegex(fields['description'], r'[<>]')
        self.assertNotIn('{', fields['description'], 'keep templating out of the description')
        self.assertLess(len(text.splitlines()), 500, 'keep SKILL.md under 500 lines')

    def test_references_resolve(self):
        text = open(SKILL_TEMPLATE, encoding='utf-8').read()
        refs = set(re.findall(r'`((?:references|scripts)/[\w.-]+)`', text))
        self.assertTrue(refs)
        for ref in refs:
            self.assertIsNotNone(source_file(ref), f'missing {ref}')
        for name in os.listdir(os.path.join(SKILL_DIR, 'references')):
            body = open(os.path.join(SKILL_DIR, 'references', name), encoding='utf-8').read()
            self.assertNotIn('skill-expertise/', body, f'{name} still points at the old Claude folder')
            for ref in set(re.findall(r'`((?:references|scripts)/[\w.-]+)`', body)):
                self.assertIsNotNone(source_file(ref), f'{name}: missing {ref}')

    def test_openai_yaml(self):
        path = os.path.join(SKILL_DIR, 'agents', 'openai.yaml')
        self.assertTrue(os.path.isfile(path))
        text = open(path, encoding='utf-8').read()
        for key in ('interface:', 'display_name:', 'short_description:', 'default_prompt:', 'policy:',
                    'allow_implicit_invocation:'):
            self.assertIn(key, text)
        self.assertIn(f'${SKILL_NAME}', text, 'default_prompt names the skill with $')
        self.assertNotIn('\t', text, 'YAML must not use tabs')

    def test_renders_for_claude_and_openai(self):
        templates = [SKILL_TEMPLATE] + [os.path.join(SKILL_DIR, 'references', n)
                                        for n in os.listdir(os.path.join(SKILL_DIR, 'references')) if n.endswith('.j2')]
        for platform in ('claude', 'openai'):
            for path in templates:
                out = render(path, platform)
                for leftover in ('{{', '{%', '{#'):
                    self.assertNotIn(leftover, out, f'{os.path.basename(path)} ({platform}) left {leftover}')
            skill = render(SKILL_TEMPLATE, platform)
            if platform == 'openai':
                self.assertIn('`mcp__Tableau__get-workbook`', skill)
                self.assertNotIn('--platform claude`', skill)
                self.assertIn('$tableau-data-app-build-record', skill)
            else:
                self.assertIn('`get-workbook`', skill)
                self.assertNotIn('mcp__Tableau__', skill)
                self.assertIn('init --platform claude', skill)

    def test_scripts_have_no_network_or_process_imports(self):
        for script in scripts():
            code = open(script, encoding='utf-8').read()
            for bad in ('socket', 'urllib', 'http.client', 'requests', 'subprocess', 'ftplib', 'smtplib'):
                self.assertNotRegex(code, r'^\s*(?:import|from)\s+%s\b' % re.escape(bad), f'{script} imports {bad}')
            self.assertNotRegex(code, r'\b(?:eval|exec)\s*\(', f'{script} calls eval or exec')

    def test_scripts_leave_no_bytecode_in_the_skill(self):
        _, tool = scripts()
        run(tool, '--help')
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(tool), '__pycache__')))

    def test_no_real_emails_or_site_hosts_anywhere_in_the_bundle(self):
        # Allowed: example.com, example.org and the reserved .test domain used by the synthetic fixtures.
        pattern = re.compile(r'[A-Za-z0-9._%+-]+@(?!example\.(?:com|org)\b)(?![A-Za-z0-9.-]*\.test\b)'
                             r'[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}|[a-z0-9-]+\.online\.tableau\.com', re.I)
        for root in {SKILL_DIR}:
            for base, _, names in os.walk(root):
                for name in names:
                    full = os.path.join(base, name)
                    if name.endswith(('.skill', '.tskill', '.zip')):
                        with zipfile.ZipFile(full) as z:
                            bodies = [(f'{name}:{m}', z.read(m).decode('utf-8', 'replace')) for m in z.namelist()]
                    elif name.endswith(('.md', '.py', '.yaml', '.json', '.txt')):
                        bodies = [(name, open(full, encoding='utf-8', errors='replace').read())]
                    else:
                        continue
                    for label, body in bodies:
                        self.assertIsNone(pattern.search(body), f'{label} holds a real-looking email or site host')


# ---------------------------------------------------------------- extractor

class TestExtractor(Base):
    def setUp(self):
        super().setUp()
        self.data, _ = self.extract(write_twbx(self.path('app.twbx'), package_files()))
        self.ds = {d['caption']: d for d in self.data['datasources']}

    def test_datasource_kinds(self):
        self.assertEqual(self.ds['Sales Published']['kind'], 'published')
        self.assertEqual(self.ds['Sales Published']['repositoryId'], 'SalesPublished')
        self.assertEqual(self.ds['Targets']['kind'], 'embedded-file')
        self.assertEqual(self.ds['Targets']['dataFiles'], ['Data/Datasources/targets.csv'])
        self.assertNotIn('Parameters', self.ds)

    def test_queried_and_used_fields(self):
        self.assertEqual(self.ds['Sales Published']['queriedFields'], ['Region', 'Sales'])
        self.assertEqual(self.ds['Sales Published']['usedFields'], ['Order Date', 'Region', 'Sales'])
        self.assertEqual(self.ds['Targets']['usedFields'], ['Region', 'Target'])
        self.assertEqual(self.data['unattributedQueryFields'], ['Ghost Field'])
        self.assertNotIn('Commented Field', json.dumps(self.data), 'comments must not count as queries')

    def test_query_time_calculations(self):
        calcs = {a['alias']: a['formula'] for a in self.data['adHocCalculations']}
        self.assertEqual(calcs['Margin'], 'SUM([Profit]) / SUM([Sales])')
        self.assertEqual(calcs['Big Orders'], 'IF [Region] = "West" THEN "Big" ELSE "Small" END')
        self.assertIsNone(calcs['Built Later'], 'a formula joined with a function call is not followed')
        self.assertEqual(sum(u['count'] for u in self.data['unresolvedFieldCaptions']), 2)

    def test_workbook_calculations(self):
        calcs = self.ds['Sales Published']['calculations']
        self.assertEqual([c['caption'] for c in calcs], ['Profit Ratio'])
        self.assertEqual(calcs[0]['formula'], 'SUM([Profit]) / SUM([Sales])')

    def test_parameters_hold_counts_not_values(self):
        self.assertEqual(self.data['parameters'][0]['allowedValueCount'], 3)
        self.assertNotIn(FAKE_PARAM_MEMBER, json.dumps(self.data))

    def test_credentials_reported_by_name_only(self):
        self.assertEqual(self.ds['Targets']['credentialAttributesPresent'], ['password'])
        dump = json.dumps(self.data)
        self.assertNotIn(FAKE_PASSWORD, dump)
        self.assertNotIn('tableau.internal.test', dump, 'server host names are never recorded')

    def test_scan_and_hints(self):
        scan = self.data['secretScan']
        self.assertEqual(scan['findings'], [], 'the author email in a .trex is expected and not reported')
        self.assertTrue(any('tableau.extensions' in n['file'] for n in scan['notScanned']))
        self.assertIn('Customer Email', self.ds['Sales Published']['personalDataFieldHints'])
        unwired = self.data['unwiredColumns'][0]
        self.assertEqual(unwired['unwired'], 1)
        self.assertIn('Owner Email', unwired['personalDataHints'])
        self.assertEqual(self.data['packages'][0]['requestedOrigins'], ['https://cdn.example.org'])

    def test_workspace_folder_equals_twbx(self):
        folder = write_workspace(self.path('ws'), package_files())
        data, _ = self.extract(folder, 'ws.json')
        for key in ('twbSha256', 'factsSha256', 'appSha256'):
            self.assertEqual(data[key], self.data[key], key)

    def test_hashes(self):
        resaved, _ = self.extract(write_twbx(self.path('b.twbx'), package_files(whitespace='\n  ')), 'b.json')
        self.assertNotEqual(resaved['twbSha256'], self.data['twbSha256'])
        self.assertEqual(resaved['factsSha256'], self.data['factsSha256'], 'a re-saved workbook keeps its facts hash')
        self.assertEqual(resaved['appSha256'], self.data['appSha256'])
        filtered, _ = self.extract(write_twbx(self.path('c.twbx'), package_files(filters="{ field: 'x' }")), 'c.json')
        self.assertNotEqual(filtered['appSha256'], self.data['appSha256'], 'an app code change shows in the app hash')
        self.assertEqual(filtered['factsSha256'], self.data['factsSha256'])
        more, _ = self.extract(write_twbx(self.path('d.twbx'), package_files(extra_query=",\n    { fieldCaption: 'Profit' }")), 'd.json')
        self.assertNotEqual(more['factsSha256'], self.data['factsSha256'], 'a new queried field changes the facts hash')


# ---------------------------------------------------------------- safety

class TestSafety(Base):
    def test_secret_in_package_reported_without_value(self):
        data, out = self.extract(write_twbx(self.path('s.twbx'), package_files(secret=True)))
        findings = data['secretScan']['findings']
        self.assertTrue(any(f['category'] == 'provider-key' and f['kind'] == 'secret' for f in findings))
        self.assertNotIn(FAKE_KEY, self.text(out))

    def test_redact_and_check(self):
        raw = self.write('t.txt', TRANSCRIPT + '\nServer=db.internal.test;Password=abcdef123456\n'
                                               'postgres://admin:pw123456@db.internal.test/sales\n'
                                               'C:\\Users\\jdoe\\Desktop\\app.twbx\n')
        clean = self.path('t.clean.txt')
        code, _, err = run(self.extractor, 'redact', raw, '--out', clean)
        self.assertEqual(code, 0, err)
        text = self.text(clean)
        for leaked in ('someone@corp.test', 'abcdefghijklmnop1234567890', 'db.internal.test', 'pw123456', 'jdoe'):
            self.assertNotIn(leaked, text)
        self.assertIn('redactions:', err)
        self.assertEqual(run(self.extractor, 'check', raw)[0], 1)
        self.assertEqual(run(self.extractor, 'check', clean)[0], 0)

    def test_zip_slip_entries_ignored(self):
        twbx = write_twbx(self.path('z.twbx'), package_files(), extra_entries=[('../evil.txt', 'x'), ('/abs.txt', 'y')])
        data, _ = self.extract(twbx)
        self.assertFalse(os.path.exists(os.path.join(os.path.dirname(self.tmp), 'evil.txt')))
        self.assertNotIn('evil.txt', json.dumps(data))

    def test_bad_inputs_exit_2_without_traceback(self):
        notzip = self.write('bad.twbx', 'this is not a zip')
        for args in (('twb', notzip), ('twb', self.path('missing.twbx')), ('twb', self.write('x.txt', 'x'))):
            code, out, err = run(self.extractor, *args)
            self.assertEqual(code, 2, args)
            self.assertNotIn('Traceback', err)

    def test_entity_expansion_is_refused_quickly(self):
        bomb = ('<?xml version="1.0"?><!DOCTYPE w [<!ENTITY a "aaaaaaaaaa">'
                + ''.join(f'<!ENTITY {chr(98 + i)} "{("&" + chr(97 + i) + ";") * 10}">' for i in range(8))
                + ']><workbook><datasources><datasource name="x" caption="&i;"/></datasources></workbook>')
        twb = self.write('bomb.twb', bomb)
        start = time.time()
        code, out, err = run(self.extractor, 'twb', twb, timeout=60)
        self.assertLess(time.time() - start, 30)
        self.assertNotIn('a' * 100000, out)
        self.assertNotIn('Traceback', err)

    def test_record_tool_bad_inputs(self):
        code, _, err = run(self.tool, 'frame', '--record', self.write('nope.json', '{"x": 1}'))
        self.assertEqual(code, 2)
        self.assertNotIn('Traceback', err)
        code, _, err = run(self.tool, 'init', '--record', self.path('r.json'), '--app', APP,
                           '--extract', self.write('bad.json', '[]'))
        self.assertEqual(code, 2)
        self.assertNotIn('Traceback', err)


# ---------------------------------------------------------------- record tool

class TestRecordFlow(Base):
    def test_init_render_validate(self):
        rec, xml = self.new_record()
        record = self.load(rec)
        self.assertEqual(record['schemaVersion'], '1.3')
        self.assertEqual(record['iterations'][0]['id'], 'it-001')
        self.assertEqual(record['iterations'][0]['actor'], 'user')
        ds = {d['caption']: d for d in record['datasources']}
        self.assertEqual([f['name'] for f in ds['Sales Published']['fields']], ['Order Date', 'Region', 'Sales'])
        self.assertEqual(ds['Sales Published']['verification'], 'unverified')
        self.assertEqual(ds['Targets']['verification'], 'not-yet-published')
        owners = {a['name']: a['datasource'] for a in record['appCalculations']}
        self.assertEqual(owners, {'Margin': 'Sales Published', 'Big Orders': None, 'Built Later': None},
                         'a formula whose fields only one datasource holds is attributed to it')
        texts = [o['text'] for o in record['openItems']]
        self.assertTrue(any('Ghost Field' in t for t in texts))
        self.assertTrue(any('datasource not determined for 2 query-time calculations' in t and 'Big Orders' in t and 'Built Later' in t for t in texts))
        self.assertEqual(set(record['parameters'][0]), {'name', 'caption', 'datatype', 'allowedValueCount', 'tag'})

        ws = write_workspace(self.path('ws'), package_files())
        out_dir = self.path('out')
        self.tool_ok('render', '--record', rec, '--workspace', ws, '--standalone-dir', out_dir)
        md = os.path.join(out_dir, f'{APP} - Build Record.md')
        js = os.path.join(out_dir, f'{APP} - build-metadata.json')
        code, out, err = run(self.tool, 'validate', '--record', js, '--build-md', md, '--extract', xml, '--workspace', ws)
        self.assertEqual(code, 0, out + err)
        self.assertNotIn('FAIL', out)
        self.assertEqual(out.count('PASS'), 7)
        self.assertEqual(run(self.extractor, 'check', md, js)[0], 0)
        self.assertFalse(os.path.exists(os.path.join(ws, 'Resources', '.agents')), 'nothing goes in a hidden folder')
        for doc, heading in (('SPEC.md', '## Resume here'), ('DESIGN.md', '## Handoff for the next developer'),
                             ('DATA-CONTRACT.md', '## Governance and review'), ('CHANGELOG.md', '## Direction log')):
            text = self.text(os.path.join(ws, 'Resources', doc))
            self.assertEqual(text.count('<!-- build-record:start'), 1, doc)
            self.assertIn('\n' + heading + '\n', text, doc)
        self.assertTrue(os.path.isfile(os.path.join(ws, 'Resources', 'build-metadata.json')))
        self.assertIn('### Query-time calculations in the app', self.text(os.path.join(ws, 'Resources', 'DESIGN.md')))
        self.assertIn('### Business preferences', self.text(os.path.join(ws, 'Resources', 'DATA-CONTRACT.md')))
        body = self.text(md)
        for heading in ('## Resume here', '## Direction log', '## Handoff for the next developer',
                        '## Governance and review', '## Provenance and gaps'):
            self.assertIn('\n' + heading + '\n', body)
        self.assertIn('Ghost Field', body)
        self.assertNotIn(FAKE_PARAM_MEMBER, body + self.text(js))
        self.assertNotIn(FAKE_PASSWORD, body + self.text(js))

    def test_direction_is_redacted_and_trimmed(self):
        words = ' '.join(f'word{i}' for i in range(60))
        rec, _ = self.new_record(direction=f'Email me at someone@corp.test about this. {words}')
        record = self.load(rec)
        direction = record['iterations'][0]['direction']
        self.assertNotIn('someone@corp.test', direction)
        self.assertLessEqual(len(direction.split()), 41)
        self.assertTrue(direction.endswith('...'))
        self.assertEqual(record['redactions'].get('email'), 1)

    def test_note_redacts_and_validates(self):
        rec, _ = self.new_record()
        notes = self.write('n.json', {
            'intent': {'text': 'Compare sales to target; contact someone@corp.test', 'tag': 'from-transcript'},
            'audience': {'text': 'regional sales managers', 'role': 'operational', 'tag': 'from-transcript'},
            'nextSteps': [{'text': 'Publish to Personal Space', 'tag': 'from-transcript'}],
            'openItems': [{'text': 'Confirm the target year', 'owner': 'datasource owner', 'tag': 'inferred'}]})
        self.tool_ok('note', '--record', rec, '--notes', notes)
        record = self.load(rec)
        self.assertNotIn('someone@corp.test', json.dumps(record))
        self.assertEqual(record['app']['role'], 'operational')
        bad = self.write('bad.json', {'openItems': [{'text': 'x', 'tag': 'confirmed-file'}]})
        self.assertEqual(run(self.tool, 'note', '--record', rec, '--notes', bad)[0], 2)
        bad = self.write('bad2.json', {'colour': 'blue'})
        self.assertEqual(run(self.tool, 'note', '--record', rec, '--notes', bad)[0], 2)

    def test_iterate_counts_and_narrative_only(self):
        rec, _ = self.new_record()
        _, xml2 = self.extract(write_twbx(self.path('b.twbx'), package_files(extra_query=",\n    { fieldCaption: 'Profit' }")), 'b.json')
        out = self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'query',
                           '--tag', 'confirmed-file', '--extract', xml2, '--change', 'added Profit to the query')
        self.assertIn('Build record updated (it-002): 1 fields, 0 calculations, 0 origins changed.', out)
        out = self.tool_ok('iterate', '--record', rec, '--actor', 'user', '--triggers', 'requirement',
                           '--tag', 'from-transcript', '--direction-file', self.write('d.txt', 'Make it monthly'))
        self.assertIn('(it-003): narrative only', out)
        record = self.load(rec)
        self.assertEqual(record['recordVersion'], 3)
        self.assertEqual([i['id'] for i in record['iterations']], ['it-001', 'it-002', 'it-003'])
        code, _, err = run(self.tool, 'iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'colour', '--tag', 'inferred')
        self.assertEqual(code, 2)

    def test_init_refuses_to_overwrite(self):
        rec, xml = self.new_record()
        self.assertEqual(run(self.tool, 'init', '--record', rec, '--app', APP, '--extract', xml)[0], 2)

    def test_tampering_is_caught(self):
        rec, xml = self.new_record()
        out_dir = self.path('out')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        md = os.path.join(out_dir, f'{APP} - Build Record.md')
        js = os.path.join(out_dir, f'{APP} - build-metadata.json')
        body = self.text(md)
        with open(md, 'w', encoding='utf-8') as handle:
            handle.write(body.replace('| real | measure | confirmed-file |', '| real | measure | inferred |', 1))
        code, out, _ = run(self.tool, 'validate', '--record', js, '--build-md', md, '--extract', xml)
        self.assertEqual(code, 1)
        self.assertIn('check 4: FAIL', out)
        with open(md, 'w', encoding='utf-8') as handle:
            handle.write(body.replace('## Handoff for the next developer', '## Handoff'))
        self.assertIn('check 2: FAIL', run(self.tool, 'validate', '--record', js, '--build-md', md)[1])
        with open(md, 'w', encoding='utf-8') as handle:
            handle.write(body + '\nContact: someone@corp.test\n')
        self.assertIn('check 6: FAIL', run(self.tool, 'validate', '--record', js, '--build-md', md)[1])
        with open(md, 'w', encoding='utf-8') as handle:
            handle.write(body)
        _, xml2 = self.extract(write_twbx(self.path('c.twbx'), package_files(filters="{ field: 'x' }")), 'c.json')
        out = run(self.tool, 'validate', '--record', js, '--build-md', md, '--extract', xml2)[1]
        self.assertIn('check 5: FAIL', out)
        ws = write_workspace(self.path('ws'), package_files())
        self.tool_ok('render', '--record', rec, '--workspace', ws, '--standalone-dir', out_dir)
        body = self.text(md)
        spec = os.path.join(ws, 'Resources', 'SPEC.md')
        text = self.text(spec)
        with open(spec, 'w', encoding='utf-8') as handle:
            handle.write(text.replace('Intent: unknown', 'Intent: changed by hand'))
        out = run(self.tool, 'validate', '--record', js, '--build-md', md, '--workspace', ws)[1]
        self.assertIn('check 7: FAIL', out)
        self.assertIn('Resources/SPEC.md differs', out)

    def test_publish_then_ground(self):
        rec, _ = self.new_record()
        self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'publish', '--tag', 'confirmed-tool',
                     '--publish-luid', '00000000-0000-0000-0000-000000000001',
                     '--published-url', 'https://tableau.example.com/#/views/TestDataApp/App')
        record = self.load(rec)
        self.assertEqual({d['caption']: d['verification'] for d in record['datasources']}['Targets'], 'unverified')
        out = self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published', '--luid', 'ds-luid-1',
                           '--metadata', self.write('m1.json', metadata_published()), '--date', '2026-12-01')
        self.assertIn('removed 1, changed 1, workbook-only (not drift) 1', out)
        self.tool_ok('ground', '--record', rec, '--caption', 'Targets', '--embedded',
                     '--metadata', self.write('m2.json', metadata_embedded()), '--date', '2026-12-01')
        record = self.load(rec)
        ds = {d['caption']: d for d in record['datasources']}
        sales = ds['Sales Published']
        self.assertEqual(sales['verification'], 'confirmed-tool')
        self.assertEqual(sales['liveFieldCount'], 40)
        self.assertEqual(sales['luid'], 'ds-luid-1')
        self.assertEqual([r['name'] for r in sales['drift']['removed']], ['Order Date'])
        self.assertEqual([c['name'] for c in sales['drift']['changed']], ['Sales'], 'real vs INTEGER changed; string vs STRING did not')
        self.assertEqual(set(sales['drift']), {'checkedAt', 'removed', 'changed', 'liveFieldCountBefore'})
        targets = ds['Targets']
        self.assertEqual([c['name'] for c in targets['drift']['changed']], ['Target'])
        self.assertEqual(record['narrative']['verificationNotes']['Targets'], 'datatype checked, role not reported')
        self.assertNotIn(FAKE_PARAM_MEMBER, json.dumps(record))
        out = self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published',
                           '--metadata', self.write('m3.json', metadata_published(total=42, sales_type='REAL')))
        self.assertIn('+2 fields live since the last check', out)
        self.assertIn('changed 0', out)

    def test_ground_multi_table_duplicate_caption(self):
        rec, _ = self.new_record()
        meta = metadata_published()
        meta['datasourceModel']['logicalTables'].append({'logicalTableId': 't2', 'caption': 'Returns'})
        meta['fieldGroups'].append({'logicalTableId': 't2', 'fields': [
            {'name': 'Region', 'fieldName': 'Region (Returns)', 'dataType': 'STRING', 'role': 'DIMENSION'}]})
        self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published', '--metadata', self.write('m.json', meta))
        fields = {f['name']: f for d in self.load(rec)['datasources'] for f in d['fields'] if d['caption'] == 'Sales Published'}
        self.assertEqual(fields['Region']['logicalTable'], 'Orders')

    def test_status_and_known_gaps(self):
        rec, _ = self.new_record()
        self.tool_ok('status', '--record', rec, '--caption', 'Sales Published', '--value', 'unverified',
                     '--reason', 'not readable through the Tableau MCP (content tag restriction)')
        md = self.tool_ok('render', '--record', rec)
        self.assertIn('Sales Published: unverified (not readable through the Tableau MCP (content tag restriction))', md)
        self.assertIn('this record is as of its last update', md)
        self.assertIn('queried fields may be under-reported', md)

    def test_frames(self):
        rec, xml = self.new_record()
        self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'package', '--tag', 'confirmed-file',
                     '--change', 'packaged')
        out = self.tool_ok('frame', '--record', rec, '--extract', xml, '--frame', 'resume')
        parts = out.strip().split('\n\n')
        self.assertEqual(parts[0], 'The record is current.')
        self.assertLessEqual(len(parts[1].splitlines()), 12)
        self.assertTrue(parts[-1].startswith('Source: record v2'))
        self.assertIn('Workbook hash: match; facts hash: match; app hash: match', parts[-1])
        out = self.tool_ok('frame', '--record', rec, '--frame', 'handoff')
        self.assertIn('Workspace layout:', out)
        self.assertIn('### Datasources', out)
        self.assertNotIn('### Fields wired', out)
        out = self.tool_ok('frame', '--record', rec, '--frame', 'governance')
        self.assertIn('### Drift', out)
        self.assertIn('### Secrets and credentials', out)
        _, xml2 = self.extract(write_twbx(self.path('c.twbx'), package_files(filters="{ field: 'x' }")), 'c.json')
        out = self.tool_ok('frame', '--record', rec, '--extract', xml2)
        self.assertTrue(out.startswith('The app code changed since the record'))
        self.assertIn('app hash: differ', out)
        out = self.tool_ok('frame', '--record', rec, '--rebuilt')
        self.assertIn('record rebuilt this session', out)

    def test_baseline_rebuild(self):
        twbx = write_twbx(self.path('app.twbx'), package_files())
        _, xml = self.extract(twbx)
        rec = self.path('rebuilt.json')
        self.tool_ok('init', '--record', rec, '--app', APP, '--extract', xml, '--baseline', '--triggers', 'publish',
                     '--source-kind', 'existing-docs')
        it = self.load(rec)['iterations'][0]
        self.assertEqual((it['actor'], it['direction'], it['tag'], it['triggers']), ('assistant', None, 'confirmed-file', ['publish']))

    def test_no_workbook_record(self):
        rec = self.path('transcript-only.json')
        self.tool_ok('init', '--record', rec, '--app', APP, '--platform', 'chatgpt', '--source-kind', 'pasted-export',
                     '--direction-file', self.write('d.txt', 'Build a sales app'))
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        md = os.path.join(out_dir, f'{APP} - Build Record.md')
        code, out, _ = run(self.tool, 'validate', '--record', os.path.join(out_dir, f'{APP} - build-metadata.json'), '--build-md', md)
        self.assertEqual(code, 0, out)
        self.assertIn('check 3: SKIP', out)
        self.assertIn('Source of direction: pasted export (ChatGPT)', self.text(md))
        self.assertIn('no workbook XML was read', self.text(md))

    def test_caps_and_many_datasources(self):
        sources, deps = [], []
        for i in range(12):
            n = 55 if i == 0 else 2
            cols = ''.join(f"<column caption='F{i}_{j:02d}' datatype='string' name='[F{i}_{j:02d}]' role='dimension' type='nominal' />"
                           for j in range(n))
            sources.append(f"<datasource caption='DS {i:02d}' inline='true' name='federated.{i}'>"
                           f"<connection class='federated' />{cols}</datasource>")
            deps.append(f"<datasource-dependencies datasource='federated.{i}'>" +
                        ''.join(f"<column name='[F{i}_{j:02d}]' datatype='string' role='dimension' />" for j in range(n)) +
                        '</datasource-dependencies>')
        twb = (f"<?xml version='1.0'?><workbook><datasources>{''.join(sources)}</datasources><worksheets>"
               f"<worksheet name='A'><table><view>{''.join(deps)}</view></table></worksheet></worksheets></workbook>")
        files = package_files()
        files[f'{APP}.twb'] = twb
        rec, xml = self.new_record(files)
        notes = self.write('n.json', {'openItems': [{'text': f'item {i}', 'tag': 'inferred'} for i in range(30)]})
        self.tool_ok('note', '--record', rec, '--notes', notes)
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        md = self.text(os.path.join(out_dir, f'{APP} - Build Record.md'))
        self.assertIn('2 omitted', md)
        self.assertIn('DS 00: first 50 of 55 used fields shown.', md)
        self.assertEqual(len(self.load(rec)['datasources'][0]['fields']), 55, 'the JSON keeps every used field')
        section1 = md.split('## Resume here')[1].split('\n## ')[0].strip().splitlines()
        self.assertLessEqual(len(section1), 24, 'section 1 is at most 25 lines with its heading')
        self.assertIn('more open items are listed in build-metadata.json', md)
        code, out, _ = run(self.tool, 'validate', '--record', os.path.join(out_dir, f'{APP} - build-metadata.json'),
                           '--build-md', os.path.join(out_dir, f'{APP} - Build Record.md'), '--extract', xml)
        self.assertEqual(code, 0, out)

    def test_pipes_and_newlines_in_tables(self):
        files = package_files()
        files[f'{APP}.twb'] = files[f'{APP}.twb'].replace(
            "formula='SUM([Profit]) / SUM([Sales])'", "formula='IF [Region] = &quot;A|B&quot;&#10;THEN 1 END'")
        rec, xml = self.new_record(files)
        md = self.tool_ok('render', '--record', rec)
        self.assertIn('IF [Region] = "A\\|B" THEN 1 END', md)
        formula = [c for d in self.load(rec)['datasources'] for c in d['calculations']][0]['formula']
        self.assertIn('\n', formula, 'the JSON keeps the formula exactly')

    def test_windows_safe_file_names(self):
        rec, _ = self.new_record()
        record = self.load(rec)
        record['app']['name'] = 'Sales: West/East?'
        with open(rec, 'w', encoding='utf-8') as handle:
            json.dump(record, handle)
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        self.assertTrue(os.path.isfile(os.path.join(out_dir, 'Sales- West-East- - Build Record.md')))

    def test_render_requires_a_workspace(self):
        rec, _ = self.new_record()
        os.makedirs(self.path('not-a-workspace'))
        self.assertEqual(run(self.tool, 'render', '--record', rec, '--workspace', self.path('not-a-workspace'))[0], 2)


class TestHardening(Base):
    def assert_input_error(self, *args):
        code, out, err = run(self.tool, *args)
        self.assertEqual(code, 2, f'{args[0]} should exit 2: {out}{err}')
        self.assertNotIn('Traceback', err)
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        return err

    def test_ground_refuses_empty_or_wrong_files(self):
        rec, _ = self.new_record()
        self.assert_input_error('ground', '--record', rec, '--caption', 'Sales Published', '--metadata', self.write('e.json', {}))
        self.assert_input_error('ground', '--record', rec, '--caption', 'Sales Published', '--metadata',
                                self.write('env.json', {'content': [{'type': 'text', 'text': 'Error: 403 Forbidden'}]}))
        bad = metadata_published()
        bad['mcp']['resultInfo']['totalFields'] = '40'
        self.assert_input_error('ground', '--record', rec, '--caption', 'Sales Published', '--metadata', self.write('b.json', bad))
        self.assertEqual({d['caption']: d['verification'] for d in self.load(rec)['datasources']}['Sales Published'],
                         'unverified', 'a refused ground leaves the record unchanged')

    def test_ground_accepts_the_mcp_envelope(self):
        rec, _ = self.new_record()
        env = {'content': [{'type': 'text', 'text': json.dumps(metadata_published())}]}
        out = self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published', '--metadata', self.write('env.json', env))
        self.assertIn('removed 1, changed 1', out)

    def test_malformed_inputs_exit_2(self):
        rec, xml = self.new_record()
        record = self.load(rec)
        no_app = dict(record)
        no_app.pop('app')
        self.assert_input_error('render', '--record', self.write('noapp.json', no_app))
        self.assert_input_error('render', '--record', self.write('noits.json', dict(record, iterations=None)))
        bad_x = self.write('badx.json', {'datasources': None})
        self.assert_input_error('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'query',
                                '--tag', 'confirmed-file', '--extract', bad_x)
        for notes in ({'openItems': 'confirm the year'}, {'openItems': [{'owner': 'x'}]}, {'nextSteps': 'publish'},
                      {'sources': 'chatgpt'}, {'redactions': {'email': 'one'}}, {'intent': 5},
                      {'appCalculationDatasources': {'Margin': 'No Such Datasource'}}, {'decisions': ['no tag or why']}):
            self.assert_input_error('note', '--record', rec, '--notes', self.write('n.json', notes))
        self.assert_input_error('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'query',
                                '--tag', 'inferred', '--date', 'yesterday')
        self.assert_input_error('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'publish',
                                '--tag', 'confirmed-tool', '--published-url', 'https://x.example.com/download?token=abc')
        self.assert_input_error('render', '--record', rec, '--standalone-dir', self.write('afile.txt', 'x'))
        os.makedirs(self.path('not-ws'), exist_ok=True)
        self.assert_input_error('prefs', '--workspace', self.path('not-ws'))
        self.assert_input_error('validate', '--record', rec, '--build-md', self.write('m.md', 'x'),
                                '--extract', self.write('list.json', []))
        self.assertEqual(self.load(rec)['recordVersion'], 1, 'refused commands change nothing')

    def test_long_and_odd_app_names(self):
        twbx = write_twbx(self.path('app.twbx'), package_files())
        _, xml = self.extract(twbx)
        rec = self.path('long.json')
        out = self.tool_ok('init', '--record', rec, '--app', 'Sales: ' + 'x' * 300, '--extract', xml)
        self.assertIn('Standalone files will be named', out)
        self.tool_ok('render', '--record', rec, '--standalone-dir', self.path('o'))
        names = os.listdir(self.path('o'))
        self.assertEqual(len(names), 2)
        self.assertTrue(all(len(n) < 200 and ':' not in n for n in names))


class TestUpdates(Base):
    def test_baseline_of_a_published_app(self):
        twbx = write_twbx(self.path('app.twbx'), package_files())
        _, xml = self.extract(twbx)
        rec = self.path('rebuilt.json')
        self.tool_ok('init', '--record', rec, '--app', APP, '--extract', xml, '--baseline', '--triggers', 'publish',
                     '--publish-luid', '00000000-0000-0000-0000-000000000002')
        record = self.load(rec)
        self.assertEqual({d['caption']: d['verification'] for d in record['datasources']}['Targets'], 'unverified')
        md = self.tool_ok('render', '--record', rec)
        self.assertIn('Workbook: published (workbook LUID is in build-metadata.json)', md)
        self.assertIn('Source of direction: none', md)
        self.assertIn('### Access\npermissions not retrieved', md)
        rec2 = self.path('local.json')
        self.tool_ok('init', '--record', rec2, '--app', APP, '--extract', xml, '--baseline', '--triggers', 'package')
        md = self.tool_ok('render', '--record', rec2)
        self.assertIn('Workbook: local package', md)
        self.assertIn('### Access\nnot retrieved (local package)', md)

    def test_verification_resets_when_fields_change(self):
        rec, _ = self.new_record()
        self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published', '--metadata', self.write('m.json', metadata_published()))
        _, xml2 = self.extract(write_twbx(self.path('b.twbx'), package_files(extra_query=",\n    { fieldCaption: 'Profit' }")), 'b.json')
        self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'query', '--tag', 'confirmed-file', '--extract', xml2)
        record = self.load(rec)
        sales = [d for d in record['datasources'] if d['caption'] == 'Sales Published'][0]
        self.assertEqual(sales['verification'], 'unverified')
        self.assertEqual(record['narrative']['verificationNotes']['Sales Published'], 'fields changed since the last check')
        self.assertIn('Sales Published: unverified (fields changed since the last check)', self.tool_ok('render', '--record', rec))

    def test_query_time_calculation_datasource(self):
        rec, _ = self.new_record()
        self.tool_ok('note', '--record', rec, '--notes', self.write('n.json', {'appCalculationDatasources': {'Big Orders': 'Targets'}}))
        record = self.load(rec)
        self.assertEqual({a['name']: a['datasource'] for a in record['appCalculations']}['Big Orders'], 'Targets')
        texts = ' '.join(o['text'] for o in record['openItems'])
        self.assertNotIn('Big Orders', texts)
        self.assertIn('query-time calculation Built Later not determined', texts)

    def test_unknown_dates(self):
        rec, _ = self.new_record()
        self.tool_ok('iterate', '--record', rec, '--actor', 'user', '--triggers', 'requirement', '--tag', 'from-transcript',
                     '--date', 'unknown', '--direction-file', self.write('d.txt', 'an older request'))
        self.assertIsNone(self.load(rec)['iterations'][-1]['date'])
        self.assertIn('| it-002 | unknown |', self.tool_ok('render', '--record', rec))

    def test_one_record_version_per_update(self):
        rec, _ = self.new_record()
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        self.assertEqual(self.load(rec)['recordVersion'], 1)
        self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published', '--metadata', self.write('m.json', metadata_published()))
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        self.assertEqual(self.load(rec)['recordVersion'], 2, 'a ground since the last render bumps once')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        self.assertEqual(self.load(rec)['recordVersion'], 2, 'a render with no change does not bump')
        self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'package', '--tag', 'confirmed-file')
        self.tool_ok('note', '--record', rec, '--notes', self.write('n.json', {'nextSteps': ['publish']}))
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        self.assertEqual(self.load(rec)['recordVersion'], 3, 'iterate plus note plus render is one bump')

    def test_resume_keeps_open_items(self):
        rec, _ = self.new_record()
        self.tool_ok('note', '--record', rec, '--notes', self.write('n.json', {
            'currentStateExtra': ['line one', 'line two'], 'nextSteps': ['a', 'b', 'c', 'd'],
            'openItems': [{'text': f'item {i}'} for i in range(4)]}))
        for i in range(4):
            self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'chart', '--tag', 'inferred',
                         '--change', f'step {i}')
        body = self.tool_ok('frame', '--record', rec).strip().split('\n\n')[0].splitlines()
        self.assertLessEqual(len(body), 12)
        self.assertTrue(any(l.startswith('Open items: (6, first 2 shown') for l in body), body)
        self.assertTrue(any(l.startswith('Next steps: (4, first 2 shown)') for l in body), body)
        self.assertEqual(sum(1 for l in body if l.startswith('- it-')), 3)

    def test_validate_compares_types_and_formulas(self):
        rec, xml = self.new_record()
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        md = os.path.join(out_dir, f'{APP} - Build Record.md')
        record = self.load(rec)
        record['datasources'][0]['fields'][0]['datatype'] = 'integer'
        bad = self.write('bad-type.json', record)
        self.assertIn('check 3: FAIL', run(self.tool, 'validate', '--record', bad, '--build-md', md, '--extract', xml)[1])
        record = self.load(rec)
        record['appCalculations'][0]['formula'] = 'SUM([Sales])'
        bad = self.write('bad-formula.json', record)
        self.assertIn('check 3: FAIL', run(self.tool, 'validate', '--record', bad, '--build-md', md, '--extract', xml)[1])
        text = self.text(md).replace('| SalesPublished | unverified | confirmed-file |', '| SalesPublished | unverified | inferred |')
        tampered = self.write('t.md', text)
        self.assertIn('check 4: FAIL', run(self.tool, 'validate', '--record', rec, '--build-md', tampered)[1])

    def test_ground_full_list(self):
        rec, _ = self.new_record()
        meta = metadata_published()
        meta.pop('mcp')
        out = self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published', '--full', '--metadata', self.write('m.json', meta))
        self.assertIn('removed 1', out)
        self.assertIn('live fields: 2', out)
        sales = [d for d in self.load(rec)['datasources'] if d['caption'] == 'Sales Published'][0]
        self.assertEqual([r['name'] for r in sales['drift']['removed']], ['Order Date'])

    def test_ground_tie_break_and_ambiguity(self):
        rec, _ = self.new_record()
        meta = metadata_published()
        meta['datasourceModel']['logicalTables'] = [{'logicalTableId': 't0', 'caption': 'Returns'},
                                                    {'logicalTableId': 't1', 'caption': 'Orders'}]
        meta['fieldGroups'].insert(0, {'logicalTableId': 't0', 'fields': [
            {'name': 'Region', 'fieldName': 'Region (Returns)', 'dataType': 'STRING', 'role': 'DIMENSION'}]})
        self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published', '--metadata', self.write('m.json', meta))
        fields = {f['name']: f for d in self.load(rec)['datasources'] if d['caption'] == 'Sales Published' for f in d['fields']}
        self.assertEqual(fields['Region']['logicalTable'], 'Orders', 'fieldName picks the right table even when listed second')
        meta['fieldGroups'][0]['fields'][0]['fieldName'] = 'Region'
        out = self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published', '--metadata', self.write('m2.json', meta))
        self.assertIn('ambiguous: Region', out)
        record = self.load(rec)
        fields = {f['name']: f for d in record['datasources'] if d['caption'] == 'Sales Published' for f in d['fields']}
        self.assertIsNone(fields['Region']['logicalTable'])
        self.assertIn('more than one logical table', record['narrative']['verificationNotes']['Sales Published'])

    def test_long_history(self):
        rec, xml = self.new_record()
        for i in range(11):
            self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'chart', '--tag', 'inferred',
                         '--change', f'step {i}')
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        md = self.text(os.path.join(out_dir, f'{APP} - Build Record.md'))
        log = md.split('## Direction log')[1]
        self.assertEqual(sum(1 for l in log.splitlines() if l.startswith('- it-')), 2)
        self.assertEqual(sum(1 for l in log.splitlines() if l.startswith('| it-')), 10)
        self.assertIn('inferred 11', md)

    def test_unpack(self):
        rec, _ = self.new_record()
        ws = write_workspace(self.path('ws'), package_files())
        self.tool_ok('render', '--record', rec, '--workspace', ws)
        packed = self.path('packed.twbx')
        with zipfile.ZipFile(packed, 'w') as z:
            for base, _, names in os.walk(ws):
                for name in names:
                    full = os.path.join(base, name)
                    z.write(full, os.path.relpath(full, ws).replace(os.sep, '/'))
        _, xml = self.extract(packed, 'packed.json')
        out = self.tool_ok('unpack', '--extract', xml, '--out-dir', self.path('u'))
        self.assertIn('Embedded record version 1', out)
        self.assertEqual(sorted(os.listdir(self.path('u'))), ['build-metadata.json', 'build-record.md'])
        _, plain = self.extract(write_twbx(self.path('plain.twbx'), package_files()), 'plain.json')
        self.assertIn('No embedded record', self.tool_ok('unpack', '--extract', plain, '--out-dir', self.path('u2')))


class TestGaps(Base):
    """Behaviors added after field test 3, and paths no field test could reach."""

    def test_claude_platform_label(self):
        _, tool = scripts()
        twbx = write_twbx(self.path('app.twbx'), package_files())
        _, xml = self.extract(twbx)
        rec = self.path('claude.json')
        code, out, err = run(tool, 'init', '--record', rec, '--app', APP, '--extract', xml, '--platform', 'claude')
        self.assertEqual(code, 0, err)
        self.assertIn('Source of direction: Claude chat', run(tool, 'render', '--record', rec)[1])

    def test_multi_batch_ground(self):
        rec, _ = self.new_record()
        meta = metadata_published()
        a = dict(meta, fieldGroups=[{'logicalTableId': 't1', 'fields': [meta['fieldGroups'][0]['fields'][0]]}])
        a['mcp'] = {'resultInfo': {'totalFields': 40, 'matchedFields': 1, 'unknownFieldNames': ['Order Date']}}
        b = dict(meta, fieldGroups=[{'logicalTableId': 't1', 'fields': [meta['fieldGroups'][0]['fields'][1]]}])
        b['mcp'] = {'resultInfo': {'totalFields': 40, 'matchedFields': 1, 'unknownFieldNames': []}}
        out = self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published',
                           '--metadata', self.write('a.json', a), '--metadata', self.write('b.json', b))
        self.assertIn('removed 1, changed 1', out)
        sales = [d for d in self.load(rec)['datasources'] if d['caption'] == 'Sales Published'][0]
        self.assertEqual(sales['verification'], 'confirmed-tool')

    def test_partial_ground_is_not_a_check(self):
        rec, _ = self.new_record()
        meta = metadata_published()
        meta['fieldGroups'][0]['fields'] = meta['fieldGroups'][0]['fields'][:1]
        meta['mcp']['resultInfo'] = {'totalFields': 40, 'matchedFields': 1, 'unknownFieldNames': []}
        out = self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published', '--metadata', self.write('m.json', meta))
        self.assertIn('not verified: only 1 of 3 used fields', out)
        record = self.load(rec)
        sales = [d for d in record['datasources'] if d['caption'] == 'Sales Published'][0]
        self.assertEqual(sales['verification'], 'unverified')
        self.assertIn('partial check', record['narrative']['verificationNotes']['Sales Published'])

    def test_concatenated_captions_and_formulas_are_not_followed(self):
        files = package_files(extra_query=",\n    { fieldCaption: 'Pro' + suffix }")
        data, _ = self.extract(write_twbx(self.path('c.twbx'), files))
        self.assertNotIn('Pro', json.dumps([d['queriedFields'] for d in data['datasources']]))
        self.assertIsNone({a['alias']: a['formula'] for a in data['adHocCalculations']}['Built Later'])

    def test_frame_reads_another_sessions_narrative(self):
        rec, xml = self.new_record()
        self.tool_ok('note', '--record', rec, '--notes', self.write('n.json', {
            'intent': {'text': 'Compare sales to target by region', 'tag': 'from-transcript'}}))
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        md = os.path.join(out_dir, f'{APP} - Build Record.md')
        foreign = self.load(rec)
        foreign['narrative'] = {}
        foreign['recordVersion'] += 1
        path = self.write('foreign.json', foreign)
        code, out, err = run(self.tool, 'frame', '--record', path)
        self.assertIn('Intent: unknown', out)
        self.assertIn('pass --build-md', err)
        out = self.tool_ok('frame', '--record', path, '--build-md', md)
        self.assertIn('Intent: Compare sales to target by region [from-transcript]', out)
        self.assertEqual(self.load(path)['narrative'], {}, 'frame never writes')

    def test_adopted_record_bumps_on_its_next_change(self):
        rec, _ = self.new_record()
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        foreign = self.load(rec)
        foreign['recordVersion'] = 7
        foreign['narrative'] = {}
        with open(rec, 'w', encoding='utf-8') as handle:
            json.dump(foreign, handle)
        self.tool_ok('adopt', '--record', rec, '--build-md', os.path.join(out_dir, f'{APP} - Build Record.md'))
        self.tool_ok('ground', '--record', rec, '--caption', 'Sales Published', '--metadata', self.write('m.json', metadata_published()))
        self.assertIn('Record version 8.', self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir))

    def test_older_schema_is_flagged_on_retrieve(self):
        rec, xml = self.new_record()
        old = self.load(rec)
        old['schemaVersion'] = '1.1'
        old.pop('appCalculations')
        path = self.write('old.json', old)
        out = self.tool_ok('frame', '--record', path, '--extract', xml)
        self.assertTrue(out.startswith('Current for the facts it holds, but it uses schema 1.1'), out)
        self.assertNotIn('The record is current.', out)

    def test_manual_extraction_record(self):
        # The path for a session without Python's help on the workbook: facts written by hand, hashes null.
        rec, _ = self.new_record()
        record = self.load(rec)
        record['xml'] = {'twbFile': f'{APP}.twb', 'twbSha256': None, 'factsSha256': None, 'appSha256': None,
                         'extractedAt': None, 'extraction': 'manual'}
        with open(rec, 'w', encoding='utf-8') as handle:
            json.dump(record, handle)
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        md = os.path.join(out_dir, f'{APP} - Build Record.md')
        code, out, _ = run(self.tool, 'validate', '--record', os.path.join(out_dir, f'{APP} - build-metadata.json'), '--build-md', md)
        self.assertEqual(code, 0, out)
        self.assertIn('check 3: SKIP - no workbook XML (xml is null or manual)', out)
        self.assertIn('extraction was manual; hashes are null and staleness cannot be checked', self.text(md))
        self.assertIn('Staleness cannot be checked', self.tool_ok('frame', '--record', rec, '--extract', self.path('xml.json')))

    def test_chatgpt_export_is_redacted_before_reading(self):
        export = [{'title': 'Sales app', 'mapping': {
            'a': {'message': {'author': {'role': 'user'}, 'create_time': 1765400000,
                              'content': {'parts': ['Build a sales app. My key is ' + FAKE_KEY + ', mail me at someone@corp.test']}}},
            'b': {'message': {'author': {'role': 'assistant'}, 'create_time': 1765400060,
                              'content': {'parts': ['Done. Connect with postgres://admin:pw123456@db.internal.test/sales']}}}}}]
        raw = self.write('conversations.json', json.dumps(export))
        clean = self.path('clean.json')
        code, _, err = run(self.extractor, 'redact', raw, '--out', clean)
        self.assertEqual(code, 0, err)
        text = self.text(clean)
        for leaked in (FAKE_KEY, 'someone@corp.test', 'pw123456', 'db.internal.test'):
            self.assertNotIn(leaked, text)
        json.loads(text)  # still valid JSON, so the export can be read after redaction
        rec = self.path('gpt.json')
        direction = self.write('d.txt', json.loads(text)[0]['mapping']['a']['message']['content']['parts'][0])
        self.tool_ok('init', '--record', rec, '--app', APP, '--platform', 'chatgpt', '--source-kind', 'uploaded-export',
                     '--direction-file', direction, '--date', '2025-12-10')
        record = self.load(rec)
        self.assertEqual(record['iterations'][0]['date'], '2025-12-10')
        self.assertIn('Source of direction: pasted export (ChatGPT)', self.tool_ok('render', '--record', rec))


class TestResourcesLayout(Base):
    """The record in Resources/ (SPEC, DESIGN, DATA-CONTRACT, CHANGELOG blocks and build-metadata.json)."""

    def workspace(self, extra=None):
        files = package_files()
        files.update(extra or {})
        return write_workspace(self.path('ws'), files)

    def test_text_outside_the_markers_is_kept(self):
        ws = self.workspace({'Resources/SPEC.md': '# Spec\n\nWritten by the authoring skill: what the app does.\n',
                             'Resources/DESIGN.md': '# Design\n\nBars by region.\n\n## Later notes\nKeep the filter panel.\n'})
        rec, _ = self.new_record()
        self.tool_ok('render', '--record', rec, '--workspace', ws)
        spec = os.path.join(ws, 'Resources', 'SPEC.md')
        with open(spec, 'a', encoding='utf-8') as handle:
            handle.write('\nAdded by the authoring skill after the block.\n')
        self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'chart', '--tag', 'inferred', '--change', 'x')
        self.tool_ok('render', '--record', rec, '--workspace', ws)
        text = self.text(spec)
        self.assertTrue(text.startswith('# Spec\n\nWritten by the authoring skill: what the app does.\n'))
        self.assertIn('Added by the authoring skill after the block.', text)
        self.assertIn('Record version: 2', text)
        self.assertEqual(text.count('<!-- build-record:start'), 1)
        design = self.text(os.path.join(ws, 'Resources', 'DESIGN.md'))
        self.assertIn('## Later notes\nKeep the filter panel.', design)
        for doc, title in (('DATA-CONTRACT.md', '# Data contract'), ('CHANGELOG.md', '# Changelog')):
            self.assertTrue(self.text(os.path.join(ws, 'Resources', doc)).startswith(title + '\n'), doc)

    def test_broken_markers_are_refused(self):
        ws = self.workspace({'Resources/SPEC.md': '# Spec\n<!-- build-record:start -->\na\n<!-- build-record:end -->\n'
                                                  '<!-- build-record:start -->\nb\n<!-- build-record:end -->\n'})
        rec, _ = self.new_record()
        code, _, err = run(self.tool, 'render', '--record', rec, '--workspace', ws)
        self.assertEqual(code, 2)
        self.assertIn('SPEC.md has 2 start and 2 end markers', err)

    def test_extractor_reads_the_new_layout(self):
        ws = self.workspace({'Resources/Agent/BusinessPreferences.md': '---\nformat: x\n---\n# Fiscal year starts in February\n# Exclude test accounts\n'})
        rec, _ = self.new_record()
        self.tool_ok('render', '--record', rec, '--workspace', ws)
        data, _ = self.extract(ws, 'ws.json')
        embedded = data['embeddedRecord']
        self.assertEqual(embedded['layout'], 'resources')
        self.assertEqual(embedded['businessPreferences'], {'present': True, 'rules': 2})
        self.assertIn('Resources/README.md', embedded['agentDocs'])
        self.assertNotIn('Resources/Agent/BusinessPreferences.md', embedded['agentDocs'])
        self.assertEqual(embedded['buildMd'], self.tool_ok('render', '--record', rec),
                         'the four blocks join back into the standalone document exactly')
        _, xml = self.extract(ws, 'ws2.json')
        self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'requirement', '--tag', 'inferred',
                     '--extract', xml)
        self.assertIn('BusinessPreferences.md holds 2 rules', self.tool_ok('render', '--record', rec))

    def test_older_layout_is_read_and_moved(self):
        rec, xml = self.new_record()
        old = self.load(rec)
        old['narrative'] = {}
        old['schemaVersion'] = '1.1'
        legacy_md = ('# Test Data App - Build Record\n\nRecord version: 1 | Last updated: 2026-12-01 | Source of direction: Claude chat\n\n'
                     '## 1. Resume here\nIntent: Compare sales to target (from-transcript)\nNext steps:\n1. Publish\nOpen items:\nnone\n\n'
                     '## 2. Direction log\n| ID | Date | What | Changed | Why | Tag |\n|---|---|---|---|---|---|\n\n'
                     '## 3. Handoff for the next developer\nSetup: query permission on Sales Published\nGotchas:\n- none recorded\n\n'
                     '## 4. Governance and review\n### Access\nnot published\n\n## 5. Provenance and gaps\nKnown gaps:\n- none\n')
        ws = self.workspace({'Resources/.agents/build-record/build-metadata.json': json.dumps(old),
                             'Resources/.agents/build-record/BUILD.md': legacy_md})
        packed = self.path('old.twbx')
        with zipfile.ZipFile(packed, 'w') as z:
            for base, _, names in os.walk(ws):
                for name in names:
                    full = os.path.join(base, name)
                    z.write(full, os.path.relpath(full, ws).replace(os.sep, '/'))
        data, xml2 = self.extract(packed, 'old.json')
        self.assertEqual(data['embeddedRecord']['layout'], 'legacy')
        out = self.tool_ok('unpack', '--extract', xml2, '--out-dir', self.path('u'))
        self.assertIn('Resources/.agents/build-record/ (before 1.8.0)', out)
        moved = self.path('u', 'build-metadata.json')
        code, _, err = run(self.tool, 'iterate', '--record', moved, '--actor', 'assistant', '--triggers', 'query', '--tag', 'inferred')
        self.assertEqual(code, 2, 'an older record needs adopt first')
        self.tool_ok('adopt', '--record', moved, '--build-md', self.path('u', 'build-record.md'))
        self.tool_ok('iterate', '--record', moved, '--actor', 'assistant', '--triggers', 'requirement', '--tag', 'inferred',
                     '--extract', xml2, '--change', 'record moved to Resources/')
        out = self.tool_ok('render', '--record', moved, '--workspace', ws)
        self.assertIn('no longer ships with the app', out)
        self.assertIn('Intent: Compare sales to target (from-transcript)', self.text(os.path.join(ws, 'Resources', 'SPEC.md')))
        self.assertTrue(os.path.isfile(os.path.join(ws, 'Resources', '.agents', 'build-record', 'BUILD.md')),
                        'the old folder is left as it was')
        self.assertEqual(self.load(os.path.join(ws, 'Resources', 'build-metadata.json'))['schemaVersion'], '1.3')

    def test_business_preferences_need_a_yes(self):
        ws = self.workspace()
        self.assertIn('0 rules', self.tool_ok('prefs', '--workspace', ws))
        out = self.tool_ok('prefs', '--workspace', ws, '--add', 'Fiscal year starts in February')
        self.assertIn('Ask the user', out)
        path = os.path.join(ws, 'Resources', 'Agent', 'BusinessPreferences.md')
        self.assertNotIn('Fiscal', self.text(path), 'nothing is written without --confirmed')
        self.tool_ok('prefs', '--workspace', ws, '--add', 'Fiscal year starts in February', '--confirmed')
        text = self.text(path)
        self.assertTrue(text.startswith('---\nformat:'), 'the front matter is kept')
        self.assertIn('\n# Fiscal year starts in February\n', text)
        self.assertEqual(run(self.tool, 'prefs', '--workspace', ws, '--add', 'fiscal year starts in february', '--confirmed')[0], 2)
        self.assertEqual(run(self.tool, 'prefs', '--workspace', ws, '--add', 'Email someone@corp.test about churn', '--confirmed')[0], 2)
        self.assertEqual(run(self.tool, 'prefs', '--workspace', ws, '--add', 'x' * 300, '--confirmed')[0], 2)
        for i in range(10):
            out = self.tool_ok('prefs', '--workspace', ws, '--add', f'Rule {i}', '--confirmed')
        self.assertIn('keep them few and short', out)

    def test_business_preferences_file_created_at_the_exact_path(self):
        files = package_files()
        files.pop('Resources/Agent/BusinessPreferences.md')
        ws = write_workspace(self.path('ws2'), files)
        out = self.tool_ok('prefs', '--workspace', ws, '--add', 'Exclude test accounts', '--confirmed')
        self.assertIn('created at that exact path', out)
        self.assertEqual(self.text(os.path.join(ws, 'Resources', 'Agent', 'BusinessPreferences.md')), '# Exclude test accounts\n')


class TestInterop(Base):
    CLAUDE_MD = """# Test Data App - Build Record

Record version: 3 | Last updated: 2026-12-01 | Source of direction: Claude chat
Workbook: published (workbook LUID is in build-metadata.json)
Workbook XML hash (sha256, first 12): n/a | Facts hash (first 12): n/a | App hash (first 12): n/a | Datasource checks: not run

## 1. Resume here
Intent: Compare sales to target by region (from-transcript)
Audience and role: operational: regional managers (from-transcript)
Current state: 2 datasources (embedded-file, published); 3 fields used; 1 calculation; 1 parameter; last change: it-003 (chart) on 2026-12-01; datasource check: not run
The target line uses the fiscal year.
Next steps:
1. Publish to Personal Space
2. Add a month filter
Open items:
1. Confirm the target year. Owner: datasource owner. (inferred)

## 2. Direction log
| ID | Date | What the user asked for | What changed | Why | Tag |
|---|---|---|---|---|---|

## 3. Handoff for the next developer
Workspace layout: Packages/x/content/src/app.js
Setup: Tableau Cloud access with query permission on Sales Published
Dependencies: none
Decisions that are not obvious:
- Bar chart. Reason: easier to compare (from-transcript)
Gotchas:
- The CSV header must keep the column order (inferred)
Rebuild or republish: use `tableau-data-app-authoring`

## 4. Governance and review
### Access
Personal Space; permissions not retrieved

## 5. Provenance and gaps
Counts by tag: confirmed-file 1
Redactions: none
Known gaps: (1) the original was not available as XML. (2) this record is as of its last update and does not contain the details of any later publish.
"""

    def test_adopt_and_upgrade_an_older_record(self):
        rec, xml = self.new_record()
        record = self.load(rec)
        record['schemaVersion'] = '1.0'
        record['narrative'] = {}
        for it in record['iterations']:
            it['trigger'] = it.pop('triggers')[0]
        record['drift'] = {'checkedAt': None, 'removed': [], 'changed': [], 'liveFieldCountBefore': None}
        for d in record['datasources']:
            d.pop('drift')
        with open(rec, 'w', encoding='utf-8') as handle:
            json.dump(record, handle)
        out = self.tool_ok('adopt', '--record', rec, '--build-md', self.write('old.md', self.CLAUDE_MD))
        self.assertIn('intent', out)
        self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'chart', '--tag', 'confirmed-file',
                     '--extract', xml, '--change', 'continued in Codex')
        upgraded = self.load(rec)
        self.assertEqual(upgraded['schemaVersion'], '1.3')
        self.assertNotIn('drift', upgraded)
        self.assertTrue(all('drift' in d for d in upgraded['datasources']))
        self.assertEqual(upgraded['iterations'][0]['triggers'], ['requirement'])
        md = self.tool_ok('render', '--record', rec)
        self.assertIn('Intent: Compare sales to target by region (from-transcript)', md)
        self.assertIn('1. Publish to Personal Space', md)
        self.assertIn('The target line uses the fiscal year.', md)
        self.assertIn('- The CSV header must keep the column order (inferred)', md)
        self.assertIn('- the original was not available as XML', md)
        self.assertEqual(md.count('this record is as of its last update'), 1)
        self.assertEqual(run(self.tool, 'adopt', '--record', rec, '--build-md', self.path('old.md'))[0], 2,
                         'adopt refuses to replace a narrative without --force')

    def test_round_trip_through_another_session(self):
        rec, _ = self.new_record()
        self.tool_ok('note', '--record', rec, '--notes', self.write('n.json', {'nextSteps': ['Publish']}))
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        md_path = os.path.join(out_dir, f'{APP} - Build Record.md')
        json_path = os.path.join(out_dir, f'{APP} - build-metadata.json')
        # Another session (Claude) updates the record: it bumps the version and rewrites BUILD.md.
        record = self.load(json_path)
        record['recordVersion'] += 1
        with open(json_path, 'w', encoding='utf-8') as handle:
            json.dump(record, handle)
        md = self.text(md_path).replace('1. Publish [inferred]', '1. Add a month filter (from-transcript)\n2. Publish (inferred)')
        with open(md_path, 'w', encoding='utf-8') as handle:
            handle.write(md)
        code, _, err = run(self.tool, 'iterate', '--record', json_path, '--actor', 'assistant', '--triggers', 'chart', '--tag', 'inferred')
        self.assertEqual(code, 2)
        self.assertIn('another session', err)
        self.tool_ok('adopt', '--record', json_path, '--build-md', md_path)
        self.tool_ok('iterate', '--record', json_path, '--actor', 'assistant', '--triggers', 'chart', '--tag', 'inferred')
        out = self.tool_ok('render', '--record', json_path)
        self.assertIn('1. Add a month filter (from-transcript)', out)

    def test_adopt_does_not_freeze_computed_lines(self):
        rec, _ = self.new_record()
        out_dir = self.path('o')
        self.tool_ok('render', '--record', rec, '--standalone-dir', out_dir)
        md_path = os.path.join(out_dir, f'{APP} - Build Record.md')
        self.tool_ok('adopt', '--record', rec, '--build-md', md_path, '--force')
        self.tool_ok('iterate', '--record', rec, '--actor', 'assistant', '--triggers', 'publish', '--tag', 'confirmed-tool',
                     '--publish-luid', '00000000-0000-0000-0000-000000000003')
        md = self.tool_ok('render', '--record', rec)
        self.assertIn('Workbook: published (workbook LUID is in build-metadata.json)', md)
        self.assertIn('### Access\npermissions not retrieved', md)
        self.assertIn('- Targets: unverified', md)
        self.assertNotIn('- Targets: not-yet-published', md)
        self.assertEqual(md.count('- Bar chart with a target line'), 1, 'iteration decisions are not adopted twice')

    def test_codex_record_embeds_and_reads_back(self):
        rec, xml = self.new_record()
        ws = write_workspace(self.path('ws'), package_files())
        self.tool_ok('render', '--record', rec, '--workspace', ws)
        packed = self.path('packed.twbx')
        with zipfile.ZipFile(packed, 'w') as z:
            for base, _, names in os.walk(ws):
                for name in names:
                    full = os.path.join(base, name)
                    z.write(full, os.path.relpath(full, ws).replace(os.sep, '/'))
        data, _ = self.extract(packed, 'packed.json')
        embedded = data['embeddedRecord']
        self.assertTrue(embedded['present'])
        self.assertEqual(embedded['buildMetadata']['schemaVersion'], '1.3')
        self.assertEqual(embedded['layout'], 'resources')
        self.assertIn('## Resume here', embedded['buildMd'])
        back = self.write('back.json', embedded['buildMetadata'])
        out = self.tool_ok('frame', '--record', back, '--extract', self.path('packed.json'))
        self.assertIn('facts hash: match', out)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--make-fixture', metavar='DIR', help='write the synthetic smoke-test files to DIR and exit')
    parser.add_argument('-v', '--verbose', action='store_true')
    parser.add_argument('-k', dest='pattern', help='run only tests whose name contains this text')
    args = parser.parse_args()
    if args.make_fixture:
        workspace = make_fixture(os.path.abspath(os.path.expanduser(args.make_fixture)))
        print(f'Wrote the synthetic app workspace {workspace}, its .twbx, transcript.txt and two metadata files.')
        return 0
    suite = unittest.TestSuite()

    def walk(tests):
        for t in tests:
            if isinstance(t, unittest.TestSuite):
                walk(t)
            elif not args.pattern or args.pattern.lower() in t.id().lower():
                suite.addTest(t)
    walk(unittest.TestLoader().loadTestsFromModule(sys.modules[__name__]))
    if suite.countTestCases() == 0:
        print(f'error: no tests match {args.pattern!r}', file=sys.stderr)
        return 1
    result = unittest.TextTestRunner(verbosity=2 if args.verbose else 1).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())
