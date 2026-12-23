#!/usr/bin/env python3
"""
record_tool.py - deterministic writer, checker and reader for Tableau data app build records.

The agent keeps the judgment (what the user asked for, why a decision was made, which tag
applies). Everything with a fixed rule lives here, so every session writes the same files:

  init      Create build-metadata.json (schema 1.3) from an extraction and the first direction,
            or a baseline record rebuilt from an existing workbook (--baseline).
  iterate   Append an iteration, refresh facts from a new extraction, bump recordVersion.
  note      Merge narrative items (intent, audience, next steps, decisions, gotchas, open items,
            known gaps, access, query-time calculation datasources) from a small JSON file.
  adopt     Take the narrative from a record document another session wrote (Claude, Codex, or an
            older version's BUILD.md), before this tool updates that record.
  status    Mark one datasource unverified or not-yet-published, with a reason.
  ground    Merge saved get-datasource-metadata responses into one datasource: verification,
            live field count and drift (removed, changed), by the skill's matching rules.
  render    Write the record: blocks in Resources/SPEC.md, DESIGN.md, DATA-CONTRACT.md and CHANGELOG.md
            plus Resources/build-metadata.json in the workspace, and a standalone copy.
  validate  Run Validation checks 1-7. Exit 1 when a check fails.
  frame     Print the Resume, Handoff or Governance answer with its provenance footer.
  unpack    Write the record embedded in a .twbx (from an extraction) to a folder.
  prefs     Count the rules in Resources/Agent/BusinessPreferences.md, or add one the user approved.

Standard library only. Run with: python3 -I record_tool.py <command> ...
It never contacts Tableau or the network: tool results are passed in as saved JSON files.
Exit codes: 0 ok, 1 a validation check failed, 2 bad input (one line on stderr).
"""

import argparse
import copy
import datetime
import importlib.util
import json
import os
import re
import sys

SCHEMA = '1.3'
HEADINGS = ['## Resume here', '## Direction log', '## Handoff for the next developer',
            '## Governance and review', '## Provenance and gaps']
LEGACY_HEADINGS = ['## 1. Resume here', '## 2. Direction log', '## 3. Handoff for the next developer',
                   '## 4. Governance and review', '## 5. Provenance and gaps']   # BUILD.md before 1.8.0
DOC_ORDER = [HEADINGS[0], HEADINGS[2], HEADINGS[3], HEADINGS[4], HEADINGS[1]]   # SPEC, DESIGN, DATA-CONTRACT, CHANGELOG
DOC_TITLES = {'SPEC.md': 'Spec', 'DESIGN.md': 'Design', 'DATA-CONTRACT.md': 'Data contract', 'CHANGELOG.md': 'Changelog'}
PREFS_MAX_RULES = 10       # our own guard: Tableau drops preferences past its count and size limits
PREFS_MAX_CHARS = 200
TABLE_HEADINGS = ['### Datasources', '### Fields wired or queried by the app', '### Calculations',
                  '### Query-time calculations in the app', '### Parameters']
TAGS = ('confirmed-file', 'confirmed-tool', 'from-transcript', 'from-docs', 'inferred')
FACT_TAGS = ('confirmed-file', 'confirmed-tool', 'from-docs')
NARRATIVE_TAGS = ('from-transcript', 'from-docs', 'inferred')
TRIGGERS = ('datasource', 'query', 'chart', 'origin', 'package', 'publish', 'requirement')
ROLES = ('strategic', 'operational', 'analytical', 'hybrid', 'unknown')
FIELD_ROW_CAP = 50
FULL_ITERATIONS = 10
DATASOURCE_TABLE_CAP = 10
DIRECTION_WORDS = 40
SECTION1_MAX_LINES = 25
RESUME_MAX_LINES = 12
DRIFT_NAMES_SHOWN = 20
DEFAULT_WORKBOOK = ('built in this chat', 'published (workbook LUID is in build-metadata.json)', 'local package')
DEFAULT_ACCESS = ('not published', 'permissions not retrieved', 'not retrieved (local package)')
TAG_AT_END = re.compile(r'[\[(](%s)[\])]\.?\s*$' % '|'.join(TAGS))


def _load_extractor():
    sys.dont_write_bytecode = True  # never write __pycache__ into the skill folder
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extract_twb_metadata.py')
    spec = importlib.util.spec_from_file_location('extract_twb_metadata', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


EXTRACTOR = _load_extractor()


class InputError(Exception):
    pass


def fail(message):
    print(f'error: {message}', file=sys.stderr)
    sys.exit(2)


def require(condition, message):
    if not condition:
        raise InputError(message)


def today():
    return datetime.date.today().isoformat()


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def parse_date(value, allow_unknown=True):
    """YYYY-MM-DD, or 'unknown' (stored as null). Default: today."""
    if value is None:
        return today()
    if allow_unknown and value.lower() == 'unknown':
        return None
    try:
        return datetime.date.fromisoformat(value).isoformat()
    except ValueError:
        raise InputError(f'--date must be YYYY-MM-DD' + (' or unknown' if allow_unknown else '') + f', not {value!r}')


def read_json(path, what='file'):
    try:
        with open(path, encoding='utf-8') as handle:
            return json.load(handle)
    except OSError as error:
        raise InputError(f'could not read the {what} {os.path.basename(path)}: {error.strerror or error}')
    except ValueError as error:
        raise InputError(f'the {what} {os.path.basename(path)} is not valid JSON: {error}')


def read_bytes(path):
    with open(path, 'rb') as handle:
        return handle.read()


def serialize(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def write_text(path, text):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(text)


def clean(text):
    return None if text is None else EXTRACTOR.redact_text(str(text))[0]


def one_line(text):
    """Redacted, with all whitespace (including line breaks) collapsed to single spaces."""
    return None if text is None else ' '.join(clean(text).split())


def trim_words(text, limit=DIRECTION_WORDS):
    words = text.split()
    return ' '.join(words) if len(words) <= limit else ' '.join(words[:limit]) + ' ...'


def key_of(field):
    """The identity the skill matches on: the caption when there is one, otherwise the name."""
    return field.get('caption') or field['name']


def safe_name(name):
    """A file-name-safe app name: Windows forbids <>:"/\\|?* and control characters; cap the length."""
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '-', str(name)).strip(' .') or 'Data App'
    return text[:150].rstrip(' .')


# ---------------------------------------------------------------- loading and saving

def empty_drift():
    return {'checkedAt': None, 'removed': [], 'changed': [], 'liveFieldCountBefore': None}


def load_record(path):
    """Read a record, check its shape, and bring older shapes (1.0 to 1.2) up to 1.3 in memory."""
    record = read_json(path, 'record')
    if isinstance(record, dict):
        record.setdefault('_readSchema', record.get('schemaVersion'))
    require(isinstance(record, dict) and isinstance(record.get('iterations'), list),
            f'{os.path.basename(path)} is not a build record (no iterations list)')
    require(isinstance(record.get('app'), dict) and record['app'].get('name'),
            f'{os.path.basename(path)} has no app name')
    require(isinstance(record.get('datasources', []), list), 'datasources must be a list')
    for i, it in enumerate(record['iterations']):
        require(isinstance(it, dict), f'iteration {i + 1} is not an object')
        it.setdefault('id', f'it-{i + 1:03d}')
        if 'triggers' not in it and 'trigger' in it:
            it['triggers'] = it.pop('trigger')
        if isinstance(it.get('triggers'), str):
            it['triggers'] = [it['triggers']]
        it.setdefault('triggers', [])
        for key in ('changes', 'decisions'):
            if not isinstance(it.get(key), list):
                it[key] = []
    old_drift = record.pop('drift', None)
    for ds in record.get('datasources', []):
        require(isinstance(ds, dict) and 'caption' in ds, 'each datasource needs a caption')
        if not isinstance(ds.get('drift'), dict):
            ds['drift'] = copy.deepcopy(old_drift) if isinstance(old_drift, dict) else empty_drift()
        ds.setdefault('liveFieldCount', None)
        ds.setdefault('fields', [])
        ds.setdefault('calculations', [])
        for f in ds['fields']:
            f.setdefault('logicalTable', None)
    for key in ('appCalculations', 'openItems', 'parameters', 'sources'):
        if not isinstance(record.get(key), list):
            record[key] = []
    for key in ('narrative', 'redactions'):
        if not isinstance(record.get(key), dict):
            record[key] = {}
    record.setdefault('recordVersion', 0)
    return record


def tool_state(record):
    state = record['narrative'].get('tool')
    return state if isinstance(state, dict) else None


def guard(record, path):
    """Refuse to write a record that another session wrote or updated since this tool last saved it."""
    state = tool_state(record)
    if state is None or state.get('syncedRecordVersion') != record.get('recordVersion'):
        raise InputError(
            f'{os.path.basename(path)} was written or updated by another session (record version '
            f'{record.get("recordVersion")}). Run "adopt --record ... --build-md [its record document]" first so '
            f'its narrative is kept')


def save_record(path, record, dirty=True):
    record.pop('_readSchema', None)
    record['schemaVersion'] = SCHEMA
    state = record['narrative'].setdefault('tool', {})
    if dirty:
        state['pending'] = True
    state['syncedRecordVersion'] = record['recordVersion']
    write_text(path, serialize(record))


def bump(record):
    record['recordVersion'] = record.get('recordVersion', 0) + 1
    record['generatedAt'] = now()


# ---------------------------------------------------------------- facts from an extraction

def fact_set(fields):
    return {(key_of(f), (f.get('datatype') or '').lower(), (f.get('role') or '').lower()) for f in fields}


def datasource_from_extract(xds, previous, app_published):
    """Returns (datasource, note) where note is a new verification note or None."""
    used = set(xds.get('usedFields') or [])
    fields = [{'name': f['name'], 'caption': f.get('caption'), 'datatype': f.get('datatype'),
               'role': f.get('role'), 'logicalTable': None, 'tag': 'confirmed-file'}
              for f in xds.get('fields') or [] if key_of(f) in used or f['name'] in used]
    calculations = [{'name': c['name'], 'caption': c.get('caption'), 'formula': c.get('formula'),
                     'tag': 'confirmed-file'} for c in xds.get('calculations') or []]
    note = None
    if previous:
        verification = previous.get('verification') or 'unverified'
        if verification == 'not-yet-published' and app_published:
            verification = 'unverified'
        if verification == 'confirmed-tool' and fact_set(fields) != fact_set(previous.get('fields', [])):
            verification, note = 'unverified', 'fields changed since the last check'
        luid, verified_at = previous.get('luid'), previous.get('verifiedAt')
        live, drift = previous.get('liveFieldCount'), previous.get('drift') or empty_drift()
        tables = {key_of(f): f.get('logicalTable') for f in previous.get('fields', [])}
        for f in fields:
            f['logicalTable'] = tables.get(key_of(f))
    else:
        verification = 'unverified' if xds.get('kind') == 'published' or app_published else 'not-yet-published'
        luid = verified_at = live = None
        drift = empty_drift()
    ds = {
        'caption': xds.get('caption'), 'kind': xds.get('kind'), 'repositoryId': xds.get('repositoryId'),
        'site': xds.get('site'), 'luid': luid, 'dataFiles': xds.get('dataFiles') or [],
        'verification': verification, 'verifiedAt': verified_at,
        'usedFields': sorted(used), 'fieldCount': xds.get('fieldCount', 0), 'liveFieldCount': live,
        'personalDataFieldHints': xds.get('personalDataFieldHints') or [],
        'drift': drift,
        'credentialAttributesPresent': xds.get('credentialAttributesPresent') or [],
        'fields': sorted(fields, key=lambda f: key_of(f).lower()),
        'calculations': sorted(calculations, key=lambda c: (c.get('caption') or c['name']).lower()),
    }
    return ds, note


def check_extraction(extraction):
    require(isinstance(extraction, dict) and isinstance(extraction.get('datasources'), list),
            'the --extract file is not output of "extract_twb_metadata.py twb"')
    for d in extraction['datasources']:
        require(isinstance(d, dict) and d.get('caption') is not None, 'an extracted datasource has no caption')
    for key in ('parameters', 'adHocCalculations', 'packages'):
        require(isinstance(extraction.get(key, []), list), f'{key} in the extraction must be a list')
    return extraction


def apply_extraction(record, extraction):
    check_extraction(extraction)
    previous = {d['caption']: d for d in record.get('datasources', [])}
    published = bool(record['app'].get('workbookLuid'))
    datasources = []
    for x in extraction['datasources']:
        ds, note = datasource_from_extract(x, previous.get(x.get('caption')), published)
        if note:
            set_note(record, ds['caption'], note)
        datasources.append(ds)
    datasources.sort(key=lambda d: (d['caption'] or '').lower())
    record['datasources'] = datasources
    captions = {d['caption'] for d in datasources}
    only = datasources[0]['caption'] if len(datasources) == 1 else None
    earlier = {a['name']: a.get('datasource') for a in record.get('appCalculations', [])
               if a.get('datasource') in captions}
    record['parameters'] = [{'name': p.get('name'), 'caption': p.get('caption'), 'datatype': p.get('datatype'),
                             'allowedValueCount': p.get('allowedValueCount'), 'tag': 'confirmed-file'}
                            for p in extraction.get('parameters', [])]
    record['appCalculations'] = [{'datasource': earlier.get(a['alias']) or only or owner_of(a.get('formula'), extraction),
                                  'name': a['alias'], 'formula': a.get('formula'), 'tag': 'confirmed-file'}
                                 for a in extraction.get('adHocCalculations', [])]
    record['origins'] = {'requested': sorted({o for p in extraction.get('packages', [])
                                              for o in p.get('requestedOrigins') or []}), 'tag': 'confirmed-file'}
    record['unattributedQueryFields'] = extraction.get('unattributedQueryFields') or []
    record['inlineDataHints'] = extraction.get('inlineDataHints') or []
    record['unresolvedFieldCaptions'] = extraction.get('unresolvedFieldCaptions') or []
    record['unwiredColumns'] = extraction.get('unwiredColumns') or []
    scan = extraction.get('secretScan') or {}
    record['secretScan'] = {'filesScanned': scan.get('filesScanned', 0), 'findings': scan.get('findings', []),
                            'skipped': scan.get('skipped', []), 'notScanned': scan.get('notScanned', [])}
    record['xml'] = {'twbFile': extraction.get('twbFile'), 'twbSha256': extraction.get('twbSha256'),
                     'factsSha256': extraction.get('factsSha256'), 'appSha256': extraction.get('appSha256'),
                     'extractedAt': now(), 'extraction': 'script'}
    package_id = next((p.get('id') for p in extraction.get('packages', []) if p.get('id')), None)
    if package_id:
        record['app']['packageId'] = package_id
    prefs = (extraction.get('embeddedRecord') or {}).get('businessPreferences')
    if isinstance(prefs, dict):
        record['businessPreferences'] = {'present': bool(prefs.get('present')), 'rules': prefs.get('rules'),
                                         'tag': 'confirmed-file'}
    refresh_extractor_items(record)


def owner_of(formula, extraction):
    """The one datasource that holds every [Field] a formula names, or None."""
    refs = set(re.findall(r'\[([^\]]+)\]', formula or ''))
    if not refs:
        return None
    owners = []
    for d in extraction.get('datasources', []):
        names = {f['name'] for f in (d.get('fields') or []) + (d.get('calculations') or [])}
        names |= {f.get('caption') for f in (d.get('fields') or []) + (d.get('calculations') or []) if f.get('caption')}
        if refs <= names:
            owners.append(d.get('caption'))
    return owners[0] if len(owners) == 1 else None


def refresh_extractor_items(record):
    """Open items the extractor produces are tagged confirmed-file and rebuilt from the facts."""
    texts = []
    if not record['datasources']:
        texts.append('datasource not wired')
    for name in record.get('unattributedQueryFields', []):
        texts.append(f'queried but not in any wired datasource: {name} (possible alias or unwired datasource, check app.js)')
    undecided = [a['name'] for a in record.get('appCalculations', []) if a.get('datasource') is None]
    if len(undecided) == 1:
        texts.append(f'datasource for the query-time calculation {undecided[0]} not determined '
                     f'(set it with note: appCalculationDatasources)')
    elif undecided:
        shown = ', '.join(undecided[:8]) + (f' and {len(undecided) - 8} more' if len(undecided) > 8 else '')
        texts.append(f'datasource not determined for {len(undecided)} query-time calculations: {shown} '
                     f'(set them with note: appCalculationDatasources)')
    record['openItems'] = [o for o in record.get('openItems', []) if o.get('tag') != 'confirmed-file'] + \
        [{'text': t, 'owner': 'app builder', 'tag': 'confirmed-file'} for t in texts]


def change_counts(before, after):
    """Added, removed or modified items between two records: fields, calculations, origins."""
    def fields(r):
        return {(d['caption'], key_of(f)): ((f.get('datatype') or '').lower(), (f.get('role') or '').lower())
                for d in r.get('datasources', []) for f in d.get('fields', [])}

    def calcs(r):
        out = {(d['caption'], c['name']): c.get('formula') for d in r.get('datasources', [])
               for c in d.get('calculations', [])}
        out.update({('app', a['name']): a.get('formula') for a in r.get('appCalculations', [])})
        return out

    def diff(a, b):
        return len(set(a) ^ set(b)) + sum(1 for k in set(a) & set(b) if a[k] != b[k])

    origins = set(before.get('origins', {}).get('requested', [])) ^ set(after.get('origins', {}).get('requested', []))
    return diff(fields(before), fields(after)), diff(calcs(before), calcs(after)), len(origins)


# ---------------------------------------------------------------- init, iterate, note, status

def check_published_url(url):
    if url is None:
        return None
    lower = url.lower()
    require(lower.startswith('https://') or lower.startswith('http://'), '--published-url must be a web address')
    require(not re.search(r'download|signature|token=|[?&](sig|x-amz|expires)', lower),
            '--published-url looks like a download link; record the view URL from the publish result instead')
    return url


def new_record(args):
    return {
        'schemaVersion': SCHEMA, 'recordVersion': 0, 'generatedAt': now(),
        'generatedBy': 'tableau-data-app-build-record',
        'app': {'name': one_line(args.app), 'packageId': None, 'workbookLuid': args.publish_luid,
                'publishedUrl': check_published_url(args.published_url),
                'role': 'unknown', 'audience': None, 'audienceTag': None},
        'sources': [{'platform': args.platform, 'kind': args.source_kind, 'capturedAt': today(),
                     'messageCount': args.message_count}],
        'xml': None, 'datasources': [], 'unattributedQueryFields': [], 'inlineDataHints': [],
        'secretScan': {'filesScanned': 0, 'findings': [], 'skipped': [], 'notScanned': []},
        'unresolvedFieldCaptions': [], 'unwiredColumns': [], 'parameters': [], 'appCalculations': [],
        'origins': {'requested': [], 'tag': 'confirmed-file'}, 'iterations': [], 'openItems': [],
        'redactions': {}, 'narrative': {},
    }


def read_direction(record, path):
    """The user's message, redacted, on one line, cut to 40 words. Redaction counts are added."""
    if not path:
        return None
    try:
        with open(path, encoding='utf-8', errors='replace') as handle:
            text, counts = EXTRACTOR.redact_text(handle.read(EXTRACTOR.MAX_TEXT_BYTES))
    except OSError as error:
        raise InputError(f'could not read the direction file {os.path.basename(path)}: {error.strerror or error}')
    for k, v in counts.items():
        record['redactions'][k] = record['redactions'].get(k, 0) + v
    text = ' '.join(text.split())
    return trim_words(text) if text else None


def make_iteration(record, args, actor, tag, triggers_text):
    triggers = [t.strip() for t in (triggers_text or '').split(',') if t.strip()]
    require(triggers and all(t in TRIGGERS for t in triggers),
            f'--triggers must be one or more of {", ".join(TRIGGERS)}; got {triggers_text!r}')
    decisions = []
    for d in args.decision or []:
        parts = [p.strip() for p in d.split('|')]
        require(len(parts) == 3 and parts[0] and parts[2] in TAGS,
                '--decision must be "text|why|tag" with one of the five tags')
        decisions.append({'text': one_line(parts[0]), 'why': one_line(parts[1]) or None, 'tag': parts[2]})
    direction = read_direction(record, args.direction_file) if actor == 'user' else None
    return {'id': f'it-{len(record["iterations"]) + 1:03d}', 'date': parse_date(args.date), 'triggers': triggers,
            'actor': actor, 'direction': direction, 'changes': [one_line(c) for c in args.change or []],
            'decisions': decisions, 'tag': tag}


def cmd_init(args):
    require(args.force or not os.path.exists(args.record),
            f'{os.path.basename(args.record)} already exists; use iterate, or pass --force to start over')
    record = new_record(args)
    if args.extract:
        apply_extraction(record, read_json(args.extract, 'extraction'))
    if args.baseline:
        # A record rebuilt from an existing workbook: one baseline iteration, no user direction.
        it = make_iteration(record, args, 'assistant', 'confirmed-file', args.triggers or 'publish')
    else:
        it = make_iteration(record, args, 'user', args.tag or 'from-transcript', args.triggers or 'requirement')
    record['iterations'].append(it)
    record['recordVersion'] = 1
    save_record(args.record, record)
    base = safe_name(record['app']['name'])
    print(f'Build record created ({it["id"]}): {len(record["datasources"])} datasources, '
          f'{sum(len(d["fields"]) for d in record["datasources"])} fields used.')
    print(f'Standalone files will be named "{base} - Build Record.md" and "{base} - build-metadata.json".')


def cmd_iterate(args):
    record = load_record(args.record)
    guard(record, args.record)
    before = copy.deepcopy(record)
    if args.publish_luid:
        record['app']['workbookLuid'] = args.publish_luid
        for d in record['datasources']:
            if d.get('verification') == 'not-yet-published':
                d['verification'] = 'unverified'
    if args.published_url:
        record['app']['publishedUrl'] = check_published_url(args.published_url)
    if args.extract:
        apply_extraction(record, read_json(args.extract, 'extraction'))
    it = make_iteration(record, args, args.actor, args.tag, args.triggers)
    record['iterations'].append(it)
    bump(record)
    save_record(args.record, record)
    if args.extract:
        k, m, o = change_counts(before, record)
        print(f'Build record updated ({it["id"]}): {k} fields, {m} calculations, {o} origins changed.')
    else:
        print(f'Build record updated ({it["id"]}): narrative only.')


NARRATIVE_TEXT = ('intent', 'workspaceLayout', 'setup', 'dependencies', 'access', 'sourceOfDirection',
                  'workbookStatus')
NARRATIVE_LISTS = ('currentStateExtra', 'nextSteps', 'decisions', 'gotchas', 'knownGaps')
NOTE_KEYS = set(NARRATIVE_TEXT) | set(NARRATIVE_LISTS) | {
    'audience', 'openItems', 'sources', 'resolveOpenItems', 'redactions', 'appCalculationDatasources'}


def tagged_item(value, where, need_why=False):
    """A narrative item: a string, or {"text", "tag"} (decisions also take "why"). Returns a clean copy."""
    if isinstance(value, str):
        require(not need_why, f'{where}: each decision is an object with "text", "why" and "tag"')
        return one_line(value)
    require(isinstance(value, dict) and isinstance(value.get('text'), str) and value['text'].strip(),
            f'{where}: each item is a string or an object with a "text" string')
    tag = value.get('tag', 'inferred')
    require(tag in TAGS, f'{where}: tag must be one of the five tags')
    item = {'text': one_line(value['text']), 'tag': tag}
    if need_why or 'why' in value:
        item['why'] = one_line(value.get('why')) or None
    return item


def cmd_note(args):
    record = load_record(args.record)
    guard(record, args.record)
    notes = read_json(args.notes, 'notes file')
    require(isinstance(notes, dict), 'the notes file must hold a JSON object')
    unknown = set(notes) - NOTE_KEYS
    require(not unknown, f'unknown keys in the notes file: {", ".join(sorted(unknown))}')
    narrative = record['narrative']
    for key in NARRATIVE_TEXT:
        if key in notes:
            value = notes[key]
            if isinstance(value, dict) and key == 'intent':
                narrative[key] = tagged_item(value, key)
                require(narrative[key]['tag'] in NARRATIVE_TAGS, 'intent is tagged from-transcript, from-docs or inferred')
            else:
                require(value is None or isinstance(value, str), f'{key} must be a string')
                narrative[key] = one_line(value) if value else None
    for key in NARRATIVE_LISTS:
        if key in notes:
            require(isinstance(notes[key], list), f'{key} must be a list')
            narrative[key] = [tagged_item(v, key, need_why=(key == 'decisions')) for v in notes[key]]
    if 'audience' in notes:
        audience = notes['audience']
        require(isinstance(audience, dict) and isinstance(audience.get('text'), str), 'audience needs a "text" string')
        require(audience.get('role', 'unknown') in ROLES, f'audience role must be one of {", ".join(ROLES)}')
        require(audience.get('tag', 'inferred') in NARRATIVE_TAGS, 'audience is tagged from-transcript, from-docs or inferred')
        record['app'].update({'audience': one_line(audience['text']), 'role': audience.get('role', 'unknown'),
                              'audienceTag': audience.get('tag', 'inferred')})
    resolved = notes.get('resolveOpenItems', [])
    require(isinstance(resolved, list), 'resolveOpenItems must be a list of open item texts')
    record['openItems'] = [o for o in record['openItems'] if o.get('text') not in set(resolved)]
    items = notes.get('openItems', [])
    require(isinstance(items, list), 'openItems must be a list')
    for item in items:
        require(isinstance(item, dict) and isinstance(item.get('text'), str) and item['text'].strip(),
                'each open item is an object with a "text" string')
        tag = item.get('tag', 'inferred')
        require(tag in NARRATIVE_TAGS, 'open items added by hand are tagged inferred, from-transcript or from-docs')
        record['openItems'].append({'text': one_line(item['text']), 'owner': one_line(item.get('owner') or 'app builder'),
                                    'tag': tag})
    sources = notes.get('sources', [])
    require(isinstance(sources, list) and all(isinstance(s, dict) for s in sources), 'sources must be a list of objects')
    record['sources'] += EXTRACTOR.clean_tree(sources)
    counts = notes.get('redactions', {})
    require(isinstance(counts, dict) and all(isinstance(v, int) and v >= 0 for v in counts.values()),
            'redactions must be an object of category: count, as the redact command prints them')
    for k, v in counts.items():
        record['redactions'][k] = record['redactions'].get(k, 0) + v
    mapping = notes.get('appCalculationDatasources', {})
    require(isinstance(mapping, dict), 'appCalculationDatasources must map a calculation name to a datasource caption')
    captions = {d['caption'] for d in record['datasources']}
    names = {a['name'] for a in record['appCalculations']}
    for name, caption in mapping.items():
        require(name in names, f'no query-time calculation named {name!r}')
        require(caption in captions, f'no datasource with caption {caption!r}')
        for a in record['appCalculations']:
            if a['name'] == name:
                a['datasource'] = caption
    if record.get('xml'):
        refresh_extractor_items(record)
    save_record(args.record, record)
    print('Narrative updated.')


def find_datasource(record, caption):
    exact = [d for d in record['datasources'] if d['caption'] == caption]
    loose = [d for d in record['datasources'] if (d['caption'] or '').strip().lower() == caption.strip().lower()]
    for matches in (exact, loose):
        if len(matches) == 1:
            return matches[0]
    raise InputError(f'no single datasource with caption {caption!r}; captions are: '
                     + ', '.join(repr(d['caption']) for d in record['datasources']))


def set_note(record, caption, note):
    notes = record['narrative'].setdefault('verificationNotes', {})
    if note:
        notes[caption] = one_line(note)
    else:
        notes.pop(caption, None)


def cmd_status(args):
    record = load_record(args.record)
    guard(record, args.record)
    ds = find_datasource(record, args.caption)
    ds['verification'] = args.value
    set_note(record, ds['caption'], args.reason)
    save_record(args.record, record)
    print(f'{ds["caption"]}: {args.value} ({one_line(args.reason)}).')


# ---------------------------------------------------------------- adopt and unpack

GENERATED_GAPS = ('this record is as of its last update', 'are built from variables and were not followed',
                  'was not scanned', 'no workbook xml was read', 'extraction was manual')


def section_lines(md, heading):
    lines = md.splitlines()
    if heading not in lines:
        return []
    out = []
    for line in lines[lines.index(heading) + 1:]:
        if line.startswith('## '):
            break
        out.append(line)
    return out


def after_label(lines, label):
    for line in lines:
        if line.startswith(label):
            return line[len(label):].strip() or None
    return None


def block(lines, start_label, stop_labels):
    """Lines after a label line, up to the next label; numbering and bullets stripped."""
    out, inside = [], False
    for line in lines:
        if line.startswith(start_label):
            inside = True
            rest = line[len(start_label):].strip()
            if rest:
                out.append(rest)
            continue
        if inside:
            if any(line.startswith(s) for s in stop_labels) or line.startswith('#'):
                break
            text = re.sub(r'^\s*(?:\d+\.|-|\*)\s+', '', line).strip()
            if text:
                out.append(text)
    return out


def cmd_adopt(args):
    """Take the narrative of a record document written by another session into the record."""
    record = load_record(args.record)
    state = tool_state(record)
    in_sync = state is not None and state.get('syncedRecordVersion') == record.get('recordVersion')
    require(not in_sync or args.force,
            'this tool wrote the latest version of the record; pass --force to replace its narrative anyway')
    keep = {k: v for k, v in record['narrative'].items() if k == 'verificationNotes'}
    if args.no_build_md:
        record['narrative'] = {**keep, 'tool': {'renderedVersion': record['recordVersion'], 'pending': False}}
        save_record(args.record, record, dirty=False)
        print('Adopted the record without a record document: the narrative starts empty.')
        return
    require(args.build_md, 'give --build-md, or --no-build-md when the other session left none')
    found = narrative_from_md(record, args.build_md)
    record['narrative'] = {**keep, **found,
                           # The other session's files count as rendered at this version, so the next change bumps it.
                           'tool': {'renderedVersion': record['recordVersion'], 'pending': False}}
    save_record(args.record, record, dirty=False)
    print(f'Adopted {len(found)} narrative items from the record document: {", ".join(sorted(found)) or "none"}.')


def narrative_from_md(record, path):
    """The narrative lines of a record document (or an older BUILD.md) written by another session."""
    try:
        md = read_bytes(path).decode('utf-8', errors='replace')
    except OSError as error:
        raise InputError(f'could not read {os.path.basename(path)}: {error.strerror or error}')
    md = EXTRACTOR.redact_text(md)[0]
    for old, new in zip(LEGACY_HEADINGS, HEADINGS):
        md = md.replace('\n' + old + '\n', '\n' + new + '\n')
    require(all(h in md.splitlines() for h in HEADINGS), 'that file does not have the five record section headings')

    def raw(text):
        return {'text': text, 'tag': None}
    s1, s3, s4 = section_lines(md, HEADINGS[0]), section_lines(md, HEADINGS[2]), section_lines(md, HEADINGS[3])
    found = {}
    intent = after_label(s1, 'Intent:')
    if intent and not intent.startswith('unknown'):
        found['intent'] = raw(intent)
    extra = block(s1, 'Current state:', ('Next steps:', 'Open items:'))[1:3]
    if extra:
        found['currentStateExtra'] = [raw(x) for x in extra]
    steps = [s for s in block(s1, 'Next steps:', ('Open items:',)) if s != 'none recorded']
    if steps:
        found['nextSteps'] = [raw(x) for x in steps[:5]]
    for key, label in (('workspaceLayout', 'Workspace layout:'), ('setup', 'Setup:'), ('dependencies', 'Dependencies:')):
        value = after_label(s3, label)
        default = (value is None or value == 'not recorded' or value.endswith('is the file that matters')
                   or (value.startswith('published datasources: ') and '; external origins: ' in value))
        if not default:
            found[key] = value
    iteration_decisions = [d.get('text', '').lower() for it in record['iterations'] for d in it.get('decisions', [])]
    decisions = [d for d in block(s3, 'Decisions that are not obvious:', ('Gotchas:',)) if d != 'none recorded'
                 and not any(t and d.lower().startswith(t) for t in iteration_decisions)]
    if decisions:
        found['decisions'] = [raw(d) for d in decisions]
    gotchas = [g for g in block(s3, 'Gotchas:', ('Rebuild or republish:',)) if g != 'none recorded']
    if gotchas:
        found['gotchas'] = [raw(x) for x in gotchas]
    access = ' '.join(block(s4, '### Access', ('###',)))
    if access and access not in DEFAULT_ACCESS:
        found['access'] = access
    for line in md.split(HEADINGS[0])[0].splitlines():
        if line.startswith('Workbook:'):
            value = line[len('Workbook:'):].strip()
            if value not in DEFAULT_WORKBOOK:
                found['workbookStatus'] = value
        match = re.search(r'Source of direction:\s*(.+)$', line)
        if match and match.group(1).strip() not in ('none', 'agent chat'):
            found['sourceOfDirection'] = match.group(1).strip()
    captions = [re.escape(d['caption']) for d in record['datasources'] if d.get('caption')]
    status_gap = re.compile(r'^(?:%s): (?:unverified|not-yet-published|confirmed-tool)\b' % '|'.join(captions)) \
        if captions else None
    gaps = []
    for g in block(section_lines(md, HEADINGS[4]), 'Known gaps:', ('Counts by tag:', 'Redactions:')):
        gaps += [p.strip(' .;') for p in re.split(r'\(\d+\)\s+', g) if p.strip(' .;')]
    gaps = [g for g in gaps if not any(s in g.lower() for s in GENERATED_GAPS)
            and not (status_gap and status_gap.match(g))]
    if gaps:
        found['knownGaps'] = gaps
    return found


def cmd_unpack(args):
    extraction = read_json(args.extract, 'extraction')
    require(isinstance(extraction, dict) and 'embeddedRecord' in extraction,
            'the --extract file is not output of "extract_twb_metadata.py twb"')
    embedded = extraction['embeddedRecord'] or {}
    if not embedded.get('present') or not isinstance(embedded.get('buildMetadata'), dict):
        print('No embedded record in this workbook.' + (' Agent docs found: ' + ', '.join(
            os.path.basename(d) for d in embedded.get('agentDocs', [])) if embedded.get('agentDocs') else ''))
        return
    os.makedirs(args.out_dir, exist_ok=True)
    write_text(os.path.join(args.out_dir, 'build-metadata.json'), serialize(embedded['buildMetadata']))
    names = ['build-metadata.json']
    if embedded.get('buildMd'):
        write_text(os.path.join(args.out_dir, 'build-record.md'), embedded['buildMd'])
        names.append('build-record.md')
    version = embedded['buildMetadata'].get('recordVersion')
    layout = 'Resources/' if embedded.get('layout') == 'resources' else 'Resources/.agents/build-record/ (before 1.8.0)'
    print(f'Embedded record version {version} ({layout}) written to the output folder: {", ".join(names)}.')
    if embedded.get('buildMdMissing'):
        print('Missing record blocks in: ' + ', '.join(embedded['buildMdMissing']))
    if 'build-record.md' in names:
        print('Pass --build-md with that build-record.md to frame, so the answer includes its narrative.')


# ---------------------------------------------------------------- business preferences

def cmd_prefs(args):
    """Count the rules Tableau Agent reads, or add one the user approved. Never renames or rewrites the file."""
    require(os.path.isdir(os.path.join(args.workspace, 'Packages')),
            f'{os.path.basename(os.path.normpath(args.workspace))} has no Packages/ folder; is it the app workspace?')
    path = os.path.join(args.workspace, *EXTRACTOR.PREFS_FILE.split('/'))
    text = None
    if os.path.exists(path):
        with open(path, encoding='utf-8', errors='replace') as handle:
            text = handle.read()
    body = text or ''
    if body.startswith('---'):
        end = body.find('\n---', 3)
        body = body[end + 4:] if end != -1 else ''
    rules = [line[2:].strip() for line in body.splitlines() if line.startswith('# ')]
    if not args.add:
        print(f'{EXTRACTOR.PREFS_FILE}: ' + ('not present' if text is None else plural(len(rules), 'rule')) + '.')
        return
    rule = ' '.join(args.add.split())
    require(rule, '--add needs the rule text')
    require(not EXTRACTOR.scan_text(rule), 'that rule matches a secret or personal-data pattern; reword it')
    require(len(rule) <= PREFS_MAX_CHARS, f'keep a rule to one short line (at most {PREFS_MAX_CHARS} characters here)')
    require(rule.lower() not in {r.lower() for r in rules}, 'that rule is already in the file')
    if not args.confirmed:
        print(f'Would add to {EXTRACTOR.PREFS_FILE}: "# {rule}". Ask the user; run again with --confirmed after a yes.')
        return
    if text is None:
        new = '# ' + rule + '\n'
    else:
        new = text.rstrip('\n') + '\n\n# ' + rule + '\n'
    write_text(path, new)
    total = len(rules) + 1
    print(f'Added to {EXTRACTOR.PREFS_FILE} ({plural(total, "rule")} now).' +
          (' The file was missing and has been created at that exact path.' if text is None else ''))
    if total > PREFS_MAX_RULES:
        print(f'  warning: {total} rules. Tableau drops preferences past its count and size limits; keep them few and short.')


# ---------------------------------------------------------------- ground

def unwrap(metadata):
    """Accept the bare tool result, or an MCP envelope {"content": [{"type": "text", "text": "<json>"}]}."""
    if isinstance(metadata, dict) and isinstance(metadata.get('content'), list) and 'fieldGroups' not in metadata:
        for part in metadata['content']:
            if isinstance(part, dict) and isinstance(part.get('text'), str):
                try:
                    inner = json.loads(part['text'])
                except ValueError:
                    continue
                if isinstance(inner, dict):
                    return inner
    return metadata


def live_fields(metadata, where):
    model = metadata.get('datasourceModel') or {}
    require(isinstance(model, dict), f'{where}: datasourceModel must be an object')
    tables = {t.get('logicalTableId'): t.get('caption') for t in model.get('logicalTables') or [] if isinstance(t, dict)}
    groups = metadata.get('fieldGroups') or []
    flat = metadata.get('fields') or []
    require(isinstance(groups, list) and isinstance(flat, list), f'{where}: fieldGroups and fields must be lists')
    out = []
    for group in groups:
        require(isinstance(group, dict) and isinstance(group.get('fields') or [], list), f'{where}: a field group is malformed')
        for f in group.get('fields') or []:
            require(isinstance(f, dict), f'{where}: a field is not an object')
            out.append({'name': f.get('name'), 'fieldName': f.get('fieldName'), 'dataType': f.get('dataType'),
                        'role': f.get('role'), 'logicalTable': tables.get(group.get('logicalTableId'))})
    for f in flat:  # a flat shape, if a server returns one
        require(isinstance(f, dict), f'{where}: a field is not an object')
        out.append({'name': f.get('name'), 'fieldName': f.get('fieldName'), 'dataType': f.get('dataType'),
                    'role': f.get('role'), 'logicalTable': None})
    return out


def cmd_ground(args):
    record = load_record(args.record)
    guard(record, args.record)
    ds = find_datasource(record, args.caption)
    live, unknown, total, have_info, have_unknown, matched = [], set(), None, False, False, None
    for path in args.metadata:
        where = os.path.basename(path)
        metadata = unwrap(read_json(path, 'metadata file'))
        require(isinstance(metadata, dict), f'{where} is not a get-datasource-metadata result')
        live += live_fields(metadata, where)
        info = (metadata.get('mcp') or {}).get('resultInfo')
        if isinstance(info, dict):
            have_info = True
            if 'unknownFieldNames' in info:
                require(isinstance(info['unknownFieldNames'] or [], list), f'{where}: unknownFieldNames must be a list')
                have_unknown = True
                unknown |= {str(n) for n in info['unknownFieldNames'] or []}
            if info.get('totalFields') is not None:
                require(isinstance(info['totalFields'], int), f'{where}: totalFields must be a whole number')
                total = info['totalFields']
            if isinstance(info.get('matchedFields'), int):
                matched = (matched or 0) + info['matchedFields']
    require(live or have_info, 'the metadata files hold no fields and no mcp.resultInfo; save the tool result '
                               'itself (the JSON with fieldGroups), not an error or an empty object')
    # Parameter values in the response are data: they are never read or copied.
    embedded = args.embedded or ds.get('kind') in ('embedded', 'embedded-file')
    by_caption = {}
    for f in live:
        by_caption.setdefault((f['name'] or '').lower(), []).append(f)
    fields = {key_of(f).lower(): f for f in ds['fields']}
    calcs = {(c.get('caption') or c['name']).lower() for c in ds['calculations']} | \
            {c['name'].lower() for c in ds['calculations']}
    if not have_unknown and args.full:
        unknown = {key_of(f) for k, f in fields.items() if k not in by_caption}
    removed, workbook_only, changed, ambiguous = [], [], [], []
    for name in sorted(unknown):
        k = name.lower()
        if k in fields:
            removed.append({'name': fields[k]['name'], 'caption': fields[k].get('caption')})
        elif k in calcs:
            workbook_only.append(name)
    for k, f in fields.items():
        matches = by_caption.get(k, [])
        if not matches:
            continue
        if len(matches) > 1:
            pick = [m for m in matches if (m['fieldName'] or '').lower() == f['name'].lower()]
            if len(pick) != 1:
                f['logicalTable'] = None
                ambiguous.append(key_of(f))
                continue  # cannot tell which field the app reads: compare nothing rather than guess
            f['logicalTable'] = pick[0]['logicalTable']
            matches = pick
        m = matches[0]
        dt_before, dt_after = (f.get('datatype') or '').lower(), (m.get('dataType') or '').lower()
        role_before, role_after = (f.get('role') or '').lower(), (m.get('role') or '').lower()
        dt_changed = bool(dt_before and dt_after) and dt_before != dt_after
        role_changed = not embedded and bool(role_before and role_after) and role_before != role_after
        if dt_changed or role_changed:
            changed.append({'name': f['name'], 'from': {'datatype': f.get('datatype'), 'role': f.get('role')},
                            'to': {'datatype': m.get('dataType'), 'role': m.get('role')}})
    before = ds.get('liveFieldCount')
    if total is None and args.full:
        total = len(live)
    day = parse_date(args.date, allow_unknown=False)
    # Every used field must be covered: found live, or reported unknown. A missing batch is not a check.
    covered = sum(1 for k in fields if k in by_caption) + sum(1 for n in unknown if n.lower() in fields)
    partial = bool(fields) and not args.full and covered < len(fields)
    ds['liveFieldCount'] = total
    ds['drift'] = {'checkedAt': day, 'removed': removed, 'changed': changed, 'liveFieldCountBefore': before}
    ds['verification'] = 'unverified' if partial else 'confirmed-tool'
    ds['verifiedAt'] = None if partial else day
    if args.luid:
        ds['luid'] = args.luid
    notes = ['datatype checked, role not reported'] if embedded else []
    if partial:
        notes.insert(0, f'partial check: {covered} of {len(fields)} used fields; pass every batch of 50')
    if ambiguous:
        notes.append(f'not compared, caption in more than one logical table: {", ".join(sorted(ambiguous))}')
    set_note(record, ds['caption'], '; '.join(notes) or None)
    save_record(args.record, record)
    delta = 'live field count not compared (first check)' if before is None or total is None else \
        f'{total - before:+d} fields live since the last check'
    print(f'{ds["caption"]}: removed {len(removed)}, changed {len(changed)}, workbook-only (not drift) '
          f'{len(workbook_only)}; live fields: {total if total is not None else "not reported"}; {delta}.')
    if matched == 0:
        print('  warning: the tool matched none of the requested fields; check the field names you sent')
    if partial:
        print(f'  not verified: only {covered} of {len(fields)} used fields were in these results; '
              f'save every batch of 50 and pass each with --metadata')

    def show(label, items):
        if items:
            more = f' and {len(items) - DRIFT_NAMES_SHOWN} more' if len(items) > DRIFT_NAMES_SHOWN else ''
            print(f'  {label}: {", ".join(items[:DRIFT_NAMES_SHOWN])}{more}')
    show('removed', [r['caption'] or r['name'] for r in removed])
    show('changed', [f'{c["name"]} ({c["from"]["datatype"]}/{c["from"]["role"]} to {c["to"]["datatype"]}/{c["to"]["role"]})'
                     for c in changed])
    show('workbook-only', workbook_only)
    show('ambiguous', ambiguous)


# ---------------------------------------------------------------- render

def cell(value):
    text = '' if value is None else str(value)
    return re.sub(r'\s*\r?\n\s*', ' ', text).replace('|', '\\|')


def table(header, rows):
    out = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    return out + ['| ' + ' | '.join(cell(v) for v in row) + ' |' for row in rows]


def plural(n, word):
    return f'{n} {word}' if n == 1 else f'{n} {word}s'


def note_for(record, ds):
    return (record.get('narrative', {}).get('verificationNotes') or {}).get(ds['caption'])


def verified_label(record, ds):
    v = ds.get('verification') or 'unverified'
    label = f'confirmed-tool ({ds.get("verifiedAt")})' if v == 'confirmed-tool' else v
    note = note_for(record, ds)
    return f'{label}; {note}' if note else label


def last_check(record):
    dates = [d['verifiedAt'] for d in record['datasources'] if d.get('verifiedAt')]
    return max(dates) if dates else 'not run'


def tagged(value, default_tag):
    if isinstance(value, dict):
        if 'tag' in value and value['tag'] is None:
            return value.get('text')  # adopted from an earlier BUILD.md: the text carries its own tag
        return f'{value.get("text")} [{value.get("tag") or default_tag}]'
    return f'{value} [{default_tag}]' if value else None


def has_direction(record):
    return any(it.get('actor') == 'user' for it in record['iterations'])


def current_state(record):
    ds = record['datasources']
    kinds = ', '.join(sorted({d['kind'] or 'unknown' for d in ds})) or 'none'
    used = sum(len(d['fields']) for d in ds)
    calcs = sum(len(d['calculations']) for d in ds) + len(record.get('appCalculations', []))
    last = record['iterations'][-1] if record['iterations'] else None
    change = f'{last["id"]} ({", ".join(last["triggers"])}) on {last.get("date") or "unknown"}' if last else 'none'
    return (f'{plural(len(ds), "datasource")} ({kinds}); {plural(used, "field")} used; '
            f'{plural(calcs, "calculation")}; {plural(len(record.get("parameters", [])), "parameter")}; '
            f'last change: {change}; datasource check: {last_check(record)}')


def intent_line(record):
    return f'Intent: {tagged(record["narrative"].get("intent"), "inferred") or "unknown [inferred]"}'


def audience_line(record):
    app = record['app']
    if app.get('audience'):
        return f'Audience and role: {app.get("role") or "unknown"}: {app["audience"]} [{app.get("audienceTag") or "inferred"}]'
    return f'Audience and role: {app.get("role") or "unknown"}: not recorded [inferred]'


def open_item_line(i, o):
    return f'{i}. {o["text"]} (owner: {o.get("owner") or "app builder"}) [{o.get("tag") or "inferred"}]'


def section1(record):
    n = record['narrative']
    lines = [HEADINGS[0], intent_line(record), audience_line(record), f'Current state: {current_state(record)}']
    lines += [tagged(x, 'inferred') for x in (n.get('currentStateExtra') or [])[:2]]
    lines.append('Next steps:')
    steps = (n.get('nextSteps') or [])[:5]
    lines += [f'{i}. {tagged(s, "inferred")}' for i, s in enumerate(steps, 1)] or ['none recorded']
    lines.append('Open items:')
    items = record.get('openItems', [])
    room = SECTION1_MAX_LINES - len(lines)
    shown = items if len(items) <= room else items[:max(room - 1, 0)]
    lines += [open_item_line(i, o) for i, o in enumerate(shown, 1)] or ['none']
    if len(shown) < len(items):
        lines.append(f'{len(items) - len(shown)} more open items are listed in build-metadata.json (openItems).')
    return lines


def iteration_row(it):
    why = '; '.join(d['why'] for d in it.get('decisions', []) if d.get('why'))
    what = '; '.join(it.get('changes') or []) or ', '.join(it.get('triggers', []))
    return [it['id'], it.get('date') or 'unknown', it.get('direction') or '(build step)', what, why, it.get('tag')]


def section2(record):
    its = sorted(record['iterations'], key=lambda i: i['id'])
    older, recent = its[:-FULL_ITERATIONS], its[-FULL_ITERATIONS:]
    lines = [HEADINGS[1], 'Latest 10 iterations in full, older ones as one line each.']
    lines += [f'- {it["id"]} ({it.get("date") or "unknown"}): {", ".join(it.get("triggers", []))}; '
              f'{" ".join((it.get("direction") or "(build step)").split())} [{it.get("tag")}]' for it in older]
    return lines + table(['ID', 'Date', 'What the user asked for ("(build step)" when direction is null)',
                          'What changed', 'Why', 'Tag'], [iteration_row(it) for it in recent])


def decision_bullets(record):
    seen, out = set(), []
    for d in (record['narrative'].get('decisions') or []) + \
            [d for it in record['iterations'] for d in it.get('decisions', [])]:
        if isinstance(d, dict) and d.get('text') and d['text'] not in seen:
            seen.add(d['text'])
            out.append(d)
    return out


def decision_line(d):
    if 'tag' in d and d['tag'] is None:
        return f'- {d["text"]}'
    return f'- {d["text"]}' + (f' (why: {d["why"]})' if d.get('why') else '') + f' [{d.get("tag") or "inferred"}]'


def decision_tag(d):
    if 'tag' in d and d['tag'] is None:
        m = TAG_AT_END.search(d['text'])
        return m.group(1) if m else 'inferred'
    return d.get('tag') or 'inferred'


def section3(record):
    n = record['narrative']
    pkg = record['app'].get('packageId') or '[package id]'
    published = [d['caption'] for d in record['datasources'] if d['kind'] == 'published']
    origins = record.get('origins', {}).get('requested', [])
    deps = n.get('dependencies') or (f'published datasources: {", ".join(published) or "none"}; '
                                     f'external origins: {", ".join(origins) or "none declared"}')
    layout = n.get('workspaceLayout') or f'Packages/{pkg}/content/src/app.js is the file that matters'
    lines = [HEADINGS[2], f'Workspace layout: {layout}', f'Setup: {n.get("setup") or "not recorded"}',
             f'Dependencies: {deps}', 'Decisions that are not obvious:']
    lines += [decision_line(d) for d in decision_bullets(record)] or ['- none recorded']
    lines.append('Gotchas:')
    lines += [f'- {tagged(g, "inferred")}' for g in (n.get('gotchas') or [])] or ['- none recorded']
    lines.append(TABLE_HEADINGS[3])
    apps = sorted(record.get('appCalculations', []), key=lambda a: ((a.get('datasource') or ''), a['name'].lower()))
    if apps:
        lines += table(['Datasource', 'Name', 'Formula as written in app.js', 'Tag'],
                       [[a.get('datasource') or 'not determined', a['name'],
                         a['formula'] if a.get('formula') is not None else '(built from variables; not followed)',
                         a.get('tag')] for a in apps])
    else:
        lines.append('none')
    lines.append('Rebuild or republish: use `tableau-data-app-authoring` (package with its packager, then publish with an explicit yes)')
    return lines


def shown_datasources(record):
    ds_all = sorted(record['datasources'], key=lambda d: (d['caption'] or '').lower())
    if len(ds_all) <= DATASOURCE_TABLE_CAP:
        return ds_all, 0
    top = sorted(ds_all, key=lambda d: (-len(d['fields']), (d['caption'] or '').lower()))[:DATASOURCE_TABLE_CAP]
    return sorted(top, key=lambda d: (d['caption'] or '').lower()), len(ds_all) - DATASOURCE_TABLE_CAP


def default_access(record):
    if record['app'].get('workbookLuid'):
        return 'permissions not retrieved'
    return 'not retrieved (local package)' if not has_direction(record) else 'not published'


def section4(record):
    ds_all = sorted(record['datasources'], key=lambda d: (d['caption'] or '').lower())
    lines = [HEADINGS[3], TABLE_HEADINGS[0]]
    lines += table(['Caption', 'Kind', 'Repository ID or data file', 'Verified', 'Tag'],
                   [[d['caption'], d['kind'], d.get('repositoryId') or ', '.join(d.get('dataFiles', [])) or 'none',
                     verified_label(record, d), 'confirmed-file'] for d in ds_all])
    shown, omitted = shown_datasources(record)
    if omitted:
        lines.append(f'Fields and calculations tables cover the {DATASOURCE_TABLE_CAP} datasources with the most '
                     f'used fields; {omitted} omitted.')
    rows, notes = [], []
    for d in shown:
        for f in d['fields'][:FIELD_ROW_CAP]:
            rows.append([d['caption'], key_of(f) + (f' ({f["logicalTable"]})' if f.get('logicalTable') else ''),
                         f.get('datatype'), f.get('role'), f.get('tag')])
        if len(d['fields']) > FIELD_ROW_CAP:
            notes.append(f'{d["caption"]}: first {FIELD_ROW_CAP} of {len(d["fields"])} used fields shown.')
    lines += [TABLE_HEADINGS[1]] + table(['Datasource', 'Field', 'Type', 'Role', 'Tag'], rows) + notes
    lines += [TABLE_HEADINGS[2]] + table(['Datasource', 'Name', 'Formula', 'Tag'],
                                         [[d['caption'], c.get('caption') or c['name'], c.get('formula'), c.get('tag')]
                                          for d in shown for c in d['calculations']])
    lines.append('Line breaks in formulas are shown as spaces here; build-metadata.json holds them exactly.')
    params = sorted(record.get('parameters', []), key=lambda p: (p.get('caption') or p['name']).lower())
    lines += [TABLE_HEADINGS[4]] + table(['Name', 'Type', 'Allowed values (count)', 'Tag'],
                                         [[p.get('caption') or p['name'], p.get('datatype'),
                                           p['allowedValueCount'] if p.get('allowedValueCount') is not None
                                           else 'range or free entry', p.get('tag')] for p in params])
    origins = record.get('origins', {}).get('requested', [])
    files = sorted({f for d in ds_all for f in d.get('dataFiles', [])})
    hints = record.get('inlineDataHints', [])
    inline = '; '.join(f'{h["file"]} ({h["kind"]}, {h["count"]})' for h in hints) if hints else 'none detected (heuristic)'
    lines += ['### External origins and hardcoded data',
              f'Origins: {", ".join(origins) or "none declared"}. Data files: {", ".join(files) or "none"}. '
              f'Inline data: {inline}.']
    scan = record.get('secretScan', {})
    findings = scan.get('findings', [])
    if findings:
        scan_text = '; '.join(f'{f["file"]}: {f["category"]} ({f["kind"]})' for f in findings)
    else:
        scan_text = 'no findings' if not scan.get('skipped') else 'not all files were scanned (see Known gaps)'
    creds = '; '.join(f'{d["caption"]}: {", ".join(d["credentialAttributesPresent"])}'
                      for d in ds_all if d.get('credentialAttributesPresent')) or 'none'
    personal = sorted({h for d in ds_all for h in d.get('personalDataFieldHints', [])} |
                      {h for u in record.get('unwiredColumns', []) for h in (u.get('personalDataHints') or [])})
    personal_text = ', '.join(personal) or 'none detected'
    if personal:
        personal_text += ('; the packaged data file and anything the app shows are readable by anyone who can '
                          'download the workbook')
    lines += ['### Secrets and credentials',
              f'Secret scan: {scan.get("filesScanned", 0)} files scanned; {scan_text}. '
              f'Credential attributes saved in connections: {creds}. '
              f'Fields queried but not in any wired datasource: {", ".join(record.get("unattributedQueryFields", [])) or "none"}. '
              f'Files not scanned (vendored or minified): {len(scan.get("notScanned", []))}. '
              f'Possible personal-data fields: {personal_text}.',
              '### Business preferences', prefs_line(record),
              '### Access', record['narrative'].get('access') or default_access(record)]
    return lines


def prefs_line(record):
    prefs = record.get('businessPreferences')
    if not isinstance(prefs, dict):
        return 'not read'
    if not prefs.get('present'):
        return 'no Resources/Agent/BusinessPreferences.md in the workbook'
    rules = prefs.get('rules')
    return ('Resources/Agent/BusinessPreferences.md holds ' + (plural(rules, 'rule') if rules is not None else 'an unread number of rules') +
            ' that Tableau Agent reads (see that file; not copied here)')


def table_rows(md, heading):
    """Body rows (lists of cells) of the first table after a heading; [] when there is none."""
    lines = md.splitlines()
    if heading not in lines:
        return None
    rows, seen = [], False
    for line in lines[lines.index(heading) + 1:]:
        if line.startswith('|'):
            seen = True
            if re.fullmatch(r'\|(-{3,}\|)+', line.replace(' ', '')):
                continue
            rows.append([c.strip() for c in re.split(r'(?<!\\)\|', line.strip())[1:-1]])
        elif seen or line.startswith('#'):
            break
    return rows[1:] if rows else []


def tag_counts(record, s4_text):
    """Count once each: every iteration, every decision bullet, every section 4 table row, every open item."""
    counts = dict.fromkeys(TAGS, 0)
    tags = [it.get('tag') for it in record['iterations']]
    tags += [decision_tag(d) for d in decision_bullets(record)]
    tags += [r[-1] for h in TABLE_HEADINGS for r in (table_rows(s4_text, h) or []) if r]
    tags += [o.get('tag') or 'inferred' for o in record.get('openItems', [])]
    for t in tags:
        if t in counts:
            counts[t] += 1
    return counts


def known_gaps(record):
    gaps = [tagged(g, 'inferred') if isinstance(g, dict) else g for g in record['narrative'].get('knownGaps') or []]
    for u in record.get('unresolvedFieldCaptions', []):
        gaps.append(f'{u["count"]} query fields or calculations in {u["file"]} are built from variables and were '
                    f'not followed; queried fields may be under-reported')
    for s in record.get('secretScan', {}).get('skipped', []):
        gaps.append(f'{s["file"]} ({s.get("bytes")} bytes) was not scanned' +
                    ('; queried fields may be under-reported' if '/content/' in s['file'] else ''))
    for d in sorted(record['datasources'], key=lambda d: (d['caption'] or '').lower()):
        note = note_for(record, d)
        if d.get('verification') != 'confirmed-tool':
            gaps.append(f'{d["caption"]}: {d.get("verification")}' + (f' ({note})' if note else ''))
    xml = record.get('xml')
    if not xml:
        gaps.append('no workbook XML was read; datasource facts are unverified and hashes are null')
    elif xml.get('extraction') == 'manual':
        gaps.append('extraction was manual; hashes are null and staleness cannot be checked')
    gaps.append('this record is as of its last update and does not contain the details of any later publish')
    return gaps


def section5(record, tables_text):
    counts = tag_counts(record, tables_text)
    red = record.get('redactions') or {}
    return [HEADINGS[4], 'Counts by tag: ' + ' | '.join(f'{t} {counts[t]}' for t in TAGS),
            'Redactions: ' + (', '.join(f'{k} {v}' for k, v in sorted(red.items())) or 'none'),
            'Known gaps:'] + [f'- {g}' for g in known_gaps(record)]


SOURCE_LABELS = {('claude', 'live-chat'): 'Claude chat', ('chatgpt', 'live-chat'): 'ChatGPT chat',
                 ('unknown', 'live-chat'): 'agent chat',
                 ('claude', 'pasted-export'): 'pasted export (Claude)', ('chatgpt', 'pasted-export'): 'pasted export (ChatGPT)',
                 ('claude', 'uploaded-export'): 'pasted export (Claude)', ('chatgpt', 'uploaded-export'): 'pasted export (ChatGPT)'}


def source_label(record):
    if record['narrative'].get('sourceOfDirection'):
        return record['narrative']['sourceOfDirection']
    kinds = {s.get('kind') for s in record.get('sources', []) if isinstance(s, dict)}
    if not has_direction(record):
        return 'existing agent docs' if 'existing-docs' in kinds else 'none'
    labels = set()
    for s in record.get('sources', []):
        if isinstance(s, dict):
            labels.add('existing agent docs' if s.get('kind') == 'existing-docs'
                       else SOURCE_LABELS.get((s.get('platform'), s.get('kind')), 'pasted export'))
    if not labels:
        return 'none'
    return labels.pop() if len(labels) == 1 else 'mixed'


def workbook_line(record):
    if record['narrative'].get('workbookStatus'):
        return record['narrative']['workbookStatus']
    if record['app'].get('workbookLuid'):
        return 'published (workbook LUID is in build-metadata.json)'
    return 'local package' if not has_direction(record) else 'built in this chat'


def render_parts(record):
    """The record in four parts, one per Resources/ doc, in the order RECORD_DOCS lists them."""
    xml = record.get('xml') or {}

    def short(h):
        return (h or 'n/a')[:12]
    last = max((it.get('date') or '' for it in record['iterations']), default='') or 'unknown'
    s3, s4 = section3(record), section4(record)
    header = [f'Record version: {record["recordVersion"]} | Last updated: {last} | Source of direction: {source_label(record)}',
              f'Workbook: {workbook_line(record)}',
              f'Workbook XML hash (sha256, first 12): {short(xml.get("twbSha256"))} | Facts hash (first 12): '
              f'{short(xml.get("factsSha256"))} | App hash (first 12): {short(xml.get("appSha256"))} | '
              f'Datasource checks: {last_check(record)}',
              'Machine-readable copy: Resources/build-metadata.json', '']
    spec = header + section1(record)
    contract = s4 + [''] + section5(record, '\n'.join(s3 + s4))
    return {'SPEC.md': spec, 'DESIGN.md': s3, 'DATA-CONTRACT.md': contract, 'CHANGELOG.md': section2(record)}


def render_md(record):
    parts = render_parts(record)
    return EXTRACTOR.join_record(record['app']['name'], ['\n'.join(parts[d]) for d in EXTRACTOR.RECORD_DOCS])


def put_block(path, title, inner):
    """Write the record's block into a Resources/ doc, leaving everything outside the markers alone."""
    block = EXTRACTOR.BLOCK_START + '\n' + inner.rstrip('\n') + '\n' + EXTRACTOR.BLOCK_END
    text = None
    if os.path.exists(path):
        with open(path, encoding='utf-8', errors='replace') as handle:
            text = handle.read()
    if text is None:
        new = '# ' + title + '\n\n' + block + '\n'
    else:
        starts, ends = text.count('<!-- build-record:start'), text.count(EXTRACTOR.BLOCK_END)
        require(starts == ends and starts <= 1, f'{os.path.basename(path)} has {starts} start and {ends} end markers; '
                                                f'fix it to one block or none, then render again')
        if starts:
            new = EXTRACTOR.BLOCK.sub(lambda m: block, text, count=1)
        else:
            new = text.rstrip('\n') + '\n\n' + block + '\n'
    if new != text:
        write_text(path, new)
        return True
    return False


def cmd_render(args):
    record = load_record(args.record)
    guard(record, args.record)
    targets = []
    if args.workspace:
        require(os.path.isdir(os.path.join(args.workspace, 'Packages')),
                f'{os.path.basename(os.path.normpath(args.workspace))} has no Packages/ folder; is it the app workspace?')
        targets.append('workspace')
    if args.standalone_dir:
        require(not os.path.isfile(args.standalone_dir), '--standalone-dir is a file, not a folder')
        targets.append('standalone')
    state = record['narrative'].setdefault('tool', {})
    if targets:
        # One recordVersion per update: iterate bumps; a ground, note or status since the last render bumps here.
        if state.get('pending') and state.get('renderedVersion') == record['recordVersion']:
            bump(record)
        state.update(pending=False, renderedVersion=record['recordVersion'], syncedRecordVersion=record['recordVersion'])
    record['schemaVersion'] = SCHEMA
    record.pop('_readSchema', None)
    text, data = render_md(record), serialize(record)
    if not targets:
        sys.stdout.write(text)
        return
    write_text(args.record, data)
    if 'workspace' in targets:
        res = os.path.join(args.workspace, 'Resources')
        parts = render_parts(record)
        changed = [doc for doc in EXTRACTOR.RECORD_DOCS
                   if put_block(os.path.join(res, doc), DOC_TITLES[doc], '\n'.join(parts[doc]))]
        write_text(os.path.join(res, 'build-metadata.json'), data)
        print('Wrote the workspace copy: blocks in Resources/' + ', '.join(EXTRACTOR.RECORD_DOCS) +
              (f' ({len(changed)} changed)' if changed else ' (unchanged)') + ', and Resources/build-metadata.json')
        if os.path.isdir(os.path.join(res, '.agents', 'build-record')):
            print('Note: the older record in Resources/.agents/build-record/ is hidden and no longer ships with the app; '
                  'the record now lives in Resources/. The old folder was left as it was.')
    if 'standalone' in targets:
        base = safe_name(record['app']['name'])
        write_text(os.path.join(args.standalone_dir, f'{base} - Build Record.md'), text)
        write_text(os.path.join(args.standalone_dir, f'{base} - build-metadata.json'), data)
        print(f'Wrote the standalone copy: "{base} - Build Record.md" and "{base} - build-metadata.json"')
    print(f'Record version {record["recordVersion"]}.')


# ---------------------------------------------------------------- validate

def check3(record, md, extraction):
    problems = []
    xds = {d.get('caption'): d for d in extraction.get('datasources', [])}
    if set(xds) != {d['caption'] for d in record['datasources']}:
        problems.append('the datasource list differs from the extraction')
    for d in record['datasources']:
        x = xds.get(d['caption'])
        if x is None:
            continue
        used = set(x.get('usedFields') or [])
        expected = sorted((f['name'], f.get('caption'), f.get('datatype'), f.get('role'))
                          for f in x.get('fields') or [] if key_of(f) in used or f['name'] in used)
        actual = sorted((f['name'], f.get('caption'), f.get('datatype'), f.get('role')) for f in d['fields'])
        if actual != expected:
            problems.append(f'{d["caption"]}: fields (names, captions, types or roles) differ from the extraction')
        if sorted((c['name'], c.get('formula')) for c in d['calculations']) != \
                sorted((c['name'], c.get('formula')) for c in x.get('calculations') or []):
            problems.append(f'{d["caption"]}: calculations or formulas differ from the extraction')
    schema_keys = {'name', 'caption', 'datatype', 'allowedValueCount', 'tag'}
    if sorted((p.get('name'), p.get('datatype'), p.get('allowedValueCount')) for p in record.get('parameters', [])) != \
            sorted((p.get('name'), p.get('datatype'), p.get('allowedValueCount')) for p in extraction.get('parameters', [])):
        problems.append('parameters differ from the extraction')
    if any(set(p) - schema_keys for p in record.get('parameters', [])):
        problems.append('a parameter carries keys outside the schema (values are never recorded)')
    if sorted((a['name'], a.get('formula')) for a in record.get('appCalculations', [])) != \
            sorted((a['alias'], a.get('formula')) for a in extraction.get('adHocCalculations', [])):
        problems.append('appCalculations does not hold one row per adHocCalculations alias with its exact formula')
    rows = table_rows(md, TABLE_HEADINGS[1]) or []
    shown, _ = shown_datasources(record)
    for d in shown:
        n_rows = sum(1 for r in rows if r and r[0].replace('\\|', '|') == d['caption'])
        expected_rows = min(len(d['fields']), FIELD_ROW_CAP)
        if n_rows != expected_rows:
            problems.append(f'{d["caption"]}: the record document fields table has {n_rows} rows, expected {expected_rows}')
    return problems


def check4(record, md):
    problems = []
    for it in record.get('iterations', []):
        if it.get('tag') not in TAGS:
            problems.append(f'{it.get("id")}: missing or unknown tag')
    for d in record.get('datasources', []):
        for f in d.get('fields', []) + d.get('calculations', []):
            if f.get('tag') not in FACT_TAGS:
                problems.append(f'{d["caption"]} / {f.get("name")}: a fact tagged {f.get("tag")!r}')
    for p in record.get('parameters', []) + record.get('appCalculations', []):
        if p.get('tag') not in FACT_TAGS:
            problems.append(f'{p.get("name")}: a fact tagged {p.get("tag")!r}')
    if record.get('origins', {}).get('tag') not in FACT_TAGS:
        problems.append('origins: not tagged with a fact tag')
    for o in record.get('openItems', []):
        if o.get('tag') not in TAGS:
            problems.append(f'open item {o.get("text")!r}: missing tag')
    for heading in TABLE_HEADINGS:
        rows = table_rows(md, heading)
        if rows is None:
            problems.append(f'{heading}: heading missing')
            continue
        if any(not r or r[-1] not in FACT_TAGS for r in rows):
            problems.append(f'{heading}: a row has no tag, or a fact row is tagged from-transcript or inferred')
    return problems


def split_parts(md):
    """The four doc parts of a whole record document, by its section headings."""
    body = md.split('\n', 2)[2] if md.startswith('# ') and md.count('\n') >= 2 else md
    cut = [body.find('\n' + HEADINGS[i] + '\n') + 1 for i in (2, 3, 1)]
    if any(c <= 0 for c in cut):
        return None
    pieces = [body[:cut[0]], body[cut[0]:cut[1]], body[cut[1]:cut[2]], body[cut[2]:]]
    return dict(zip(EXTRACTOR.RECORD_DOCS, (x.rstrip('\n') for x in pieces)))


def compare_workspace(args):
    problems = []
    res = os.path.join(args.workspace, 'Resources')
    try:
        if read_bytes(args.record) != read_bytes(os.path.join(res, 'build-metadata.json')):
            problems.append('Resources/build-metadata.json differs from the standalone copy')
    except OSError:
        problems.append('Resources/build-metadata.json is missing')
    parts = split_parts(read_bytes(args.build_md).decode('utf-8', errors='replace'))
    if parts is None:
        return problems + ['the standalone record document cannot be split into its four parts']
    for doc in EXTRACTOR.RECORD_DOCS:
        try:
            text = read_bytes(os.path.join(res, doc)).decode('utf-8', errors='replace')
        except OSError:
            problems.append(f'Resources/{doc} is missing')
            continue
        block = EXTRACTOR.record_block(text)
        if block is None:
            problems.append(f'Resources/{doc} has no single build-record block')
        elif block.rstrip('\n') != parts[doc]:
            problems.append(f'the block in Resources/{doc} differs from the standalone copy')
    return problems


def cmd_validate(args):
    statuses = []

    def report(number, problems=None, skip=None):
        status = 'SKIP' if skip else ('FAIL' if problems else 'PASS')
        statuses.append(status)
        detail = skip or '; '.join(problems or [])[:600]
        print(f'check {number}: {status}' + (f' - {detail}' if detail else ''))

    try:
        raw_record = json.loads(read_bytes(args.record).decode('utf-8'))
    except (OSError, ValueError) as error:
        report(1, [f'could not load the record: {error}'])
        sys.exit(1)
    report(1, [] if isinstance(raw_record, dict) and raw_record.get('schemaVersion') == SCHEMA else
           [f'schemaVersion is {raw_record.get("schemaVersion") if isinstance(raw_record, dict) else None!r}, expected {SCHEMA!r}'])
    try:
        md = read_bytes(args.build_md).decode('utf-8')
    except (OSError, ValueError) as error:
        report(2, [f'could not read the record document: {error}'])
        sys.exit(1)
    positions = [md.find('\n' + h + '\n') for h in DOC_ORDER]
    report(2, [] if all(p >= 0 for p in positions) and positions == sorted(positions)
           else ['the five section headings are missing or out of order'])
    record = load_record(args.record)  # normalized copy for the remaining checks
    extraction = check_extraction(read_json(args.extract, 'extraction')) if args.extract else None
    no_xml = not record.get('xml') or record['xml'].get('extraction') == 'manual'
    skip_reason = ('narrative-only update' if args.narrative_only else
                   'no workbook XML (xml is null or manual)' if no_xml else
                   'no --extract given' if extraction is None else None)
    report(3, check3(record, md, extraction) if not skip_reason else None, skip=skip_reason)
    report(4, check4(record, md))
    if skip_reason:
        report(5, skip=skip_reason)
    else:
        report(5, [f'{k} differs from the extraction' for k in ('twbSha256', 'factsSha256', 'appSha256')
                   if record['xml'].get(k) != extraction.get(k)])
    problems = []
    for path in (args.record, args.build_md):
        counts = EXTRACTOR.scan_text(read_bytes(path).decode('utf-8', errors='replace'))
        if counts:
            problems.append(f'{os.path.basename(path)}: ' + ', '.join(f'{k} {v}' for k, v in sorted(counts.items())))
    report(6, problems)
    if args.workspace:
        report(7, compare_workspace(args))
    else:
        report(7, skip='no --workspace given (standalone copy only)')
    sys.exit(1 if 'FAIL' in statuses else 0)


# ---------------------------------------------------------------- frame

def footer(record, extraction, rebuilt):
    check = last_check(record)
    if rebuilt:
        return ('Source: record rebuilt this session from the workbook (no earlier record); hashes recorded now. '
                f'Datasource check: {check}. As of {today()}.')
    xml = record.get('xml') or {}

    def compare(key):
        if not extraction or not xml.get(key) or not extraction.get(key):
            return 'n/a'
        return 'match' if xml[key] == extraction[key] else 'differ'
    updated = max((it.get('date') or '' for it in record['iterations']), default='') or 'unknown'
    return (f'Source: record v{record.get("recordVersion")}, updated {updated}. Workbook hash: {compare("twbSha256")}; '
            f'facts hash: {compare("factsSha256")}; app hash: {compare("appSha256")}. Datasource check: {check}. '
            f'As of {today()}.')


def staleness(record, extraction):
    xml = record.get('xml') or {}
    if not extraction:
        return None
    if not xml.get('factsSha256'):
        return 'Staleness cannot be checked (the record has no hashes).'
    twb = xml.get('twbSha256') == extraction.get('twbSha256')
    facts = xml.get('factsSha256') == extraction.get('factsSha256')
    app = xml.get('appSha256') is None or xml.get('appSha256') == extraction.get('appSha256')
    if not facts:
        updated = max((it.get('date') or '' for it in record['iterations']), default='') or 'unknown'
        return (f'The app changed after the record was last updated on {updated}: use the fresh extraction for '
                f'facts and treat the narrative as possibly stale.')
    if not app:
        return 'The app code changed since the record (queries, filters or charts may differ) but its datasources and fields did not.'
    if not twb:
        return 'The workbook was re-saved but nothing in it changed.'
    return 'The record is current.'


def resume_lines(record):
    """Section 1 in fixed slots, then the last 3 iterations: never more than 12 lines."""
    n = record['narrative']
    steps = (n.get('nextSteps') or [])[:5]
    items = record.get('openItems', [])
    lines = [intent_line(record), f'Current state: {current_state(record)}']
    lines.append('Next steps:' + ('' if steps else ' none recorded') +
                 (f' ({len(steps)}, first 2 shown)' if len(steps) > 2 else ''))
    lines += [f'{i}. {tagged(s, "inferred")}' for i, s in enumerate(steps[:2], 1)]
    lines.append('Open items:' + ('' if items else ' none') +
                 (f' ({len(items)}, first 2 shown; the rest are in the record)' if len(items) > 2 else ''))
    lines += [open_item_line(i, o) for i, o in enumerate(items[:2], 1)]
    its = sorted(record['iterations'], key=lambda i: i['id'])
    room = RESUME_MAX_LINES - len(lines) - 1
    lines.append('Last iterations:')
    lines += [f'- {it["id"]} ({it.get("date") or "unknown"}, {", ".join(it.get("triggers", []))}): '
              f'{trim_words(it.get("direction") or "; ".join(it.get("changes") or []) or "(build step)", 20)}'
              for it in its[-min(3, room):]]
    return lines


def cmd_frame(args):
    record = load_record(args.record)
    extraction = check_extraction(read_json(args.extract, 'extraction')) if args.extract else None
    state = tool_state(record)
    foreign = state is None or state.get('syncedRecordVersion') != record.get('recordVersion')
    if foreign and args.build_md:
        # Read-only: take the narrative from the other session's record document in memory; nothing is saved.
        keep = {k: v for k, v in record['narrative'].items() if k == 'verificationNotes'}
        record['narrative'] = {**keep, **narrative_from_md(record, args.build_md)}
    elif foreign and not set(record['narrative']) - {'verificationNotes', 'tool'}:
        print('Note: this record was written by another session and its narrative is in its record document; '
              'pass --build-md to include intent, next steps and decisions.', file=sys.stderr)
    if args.frame == 'resume':
        lines = resume_lines(record)
    elif args.frame == 'handoff':
        s4 = section4(record)
        lines = section1(record) + [''] + section3(record) + [''] + s4[1:s4.index(TABLE_HEADINGS[1])]
    else:
        lines = section4(record)[1:] + ['', '### Drift']
        for d in sorted(record['datasources'], key=lambda d: (d['caption'] or '').lower()):
            drift = d.get('drift') or empty_drift()
            before, live = drift.get('liveFieldCountBefore'), d.get('liveFieldCount')
            size = 'live field count not compared' if before is None or live is None else \
                f'{live - before:+d} fields live since the previous check'
            lines.append(f'{d["caption"]}: ' + (f'removed {len(drift["removed"])}, changed {len(drift["changed"])}; '
                                                f'{size}; checked {drift["checkedAt"]}' if drift.get('checkedAt')
                                                else 'not checked'))
            for label, items in (('removed', [r.get('caption') or r['name'] for r in drift['removed']]),
                                 ('changed', [c['name'] for c in drift['changed']])):
                if items:
                    more = f' and {len(items) - DRIFT_NAMES_SHOWN} more' if len(items) > DRIFT_NAMES_SHOWN else ''
                    lines.append(f'  {label}: {", ".join(items[:DRIFT_NAMES_SHOWN])}{more}')
    note = staleness(record, extraction)
    read_schema = record.pop('_readSchema', SCHEMA)
    if note and read_schema != SCHEMA and note == 'The record is current.':
        note = (f'Current for the facts it holds, but it uses schema {read_schema}, which may lack query-time calculations '
                f'and some checks: run iterate with a fresh extraction before relying on it.')
    elif read_schema != SCHEMA:
        lines = [f'This record uses schema {read_schema}: query-time calculations and some checks arrive with its next '
                 f'update (iterate with a fresh extraction).'] + lines
    if note and not args.rebuilt:
        lines = [note, ''] + lines
    print('\n'.join(lines))
    print()
    print(footer(record, extraction, args.rebuilt))


# ---------------------------------------------------------------- CLI

def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(prog='record_tool.py', description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)

    def iteration_args(p, init):
        p.add_argument('--triggers', required=not init, help='comma list of: ' + ', '.join(TRIGGERS))
        p.add_argument('--direction-file', help='text file holding the user message; redacted and cut to 40 words')
        p.add_argument('--change', action='append', help='what changed (repeatable)')
        p.add_argument('--decision', action='append', help='"text|why|tag" (repeatable)')
        p.add_argument('--tag', required=not init, choices=TAGS, help='the iteration tag')
        p.add_argument('--date', help='YYYY-MM-DD, or "unknown" (default: today)')
        p.add_argument('--publish-luid', help='workbook LUID from the publish result or get-workbook')
        p.add_argument('--published-url', help='view URL from the publish result or get-workbook (never a download link)')

    p = sub.add_parser('init', help='create a record')
    p.add_argument('--record', required=True, help='path of build-metadata.json to create')
    p.add_argument('--app', required=True, help='app name, as in the workbook')
    p.add_argument('--extract', help='output of extract_twb_metadata.py twb (omit when there is no workbook yet)')
    p.add_argument('--platform', default='unknown', choices=('claude', 'chatgpt', 'unknown'),
                   help='where the direction came from (a live Codex chat: unknown)')
    p.add_argument('--source-kind', default='live-chat',
                   choices=('live-chat', 'pasted-export', 'uploaded-export', 'existing-docs'))
    p.add_argument('--message-count', type=int)
    p.add_argument('--baseline', action='store_true',
                   help='rebuilt from an existing workbook: it-001 is an assistant baseline, tag confirmed-file')
    p.add_argument('--force', action='store_true', help='overwrite an existing record')
    iteration_args(p, init=True)
    p.set_defaults(func=cmd_init)

    p = sub.add_parser('iterate', help='append an iteration')
    p.add_argument('--record', required=True)
    p.add_argument('--actor', required=True, choices=('user', 'assistant'))
    p.add_argument('--extract', help='fresh extraction; omit for a narrative-only update')
    iteration_args(p, init=False)
    p.set_defaults(func=cmd_iterate)

    p = sub.add_parser('note', help='merge narrative items from a JSON file')
    p.add_argument('--record', required=True)
    p.add_argument('--notes', required=True)
    p.set_defaults(func=cmd_note)

    p = sub.add_parser('adopt', help='take the narrative from a record document another session wrote')
    p.add_argument('--record', required=True)
    p.add_argument('--build-md', help='its "[App] - Build Record.md", the build-record.md from unpack, or an older BUILD.md')
    p.add_argument('--no-build-md', action='store_true', help='the other session left no record document')
    p.add_argument('--force', action='store_true', help='replace a narrative this tool wrote')
    p.set_defaults(func=cmd_adopt)

    p = sub.add_parser('status', help='mark a datasource unverified or not-yet-published')
    p.add_argument('--record', required=True)
    p.add_argument('--caption', required=True)
    p.add_argument('--value', required=True, choices=('unverified', 'not-yet-published'))
    p.add_argument('--reason', required=True)
    p.set_defaults(func=cmd_status)

    p = sub.add_parser('ground', help='merge saved get-datasource-metadata results')
    p.add_argument('--record', required=True)
    p.add_argument('--caption', required=True, help='datasource caption in the record')
    p.add_argument('--metadata', required=True, action='append',
                   help='saved get-datasource-metadata result (repeat for each batch of 50 fields)')
    p.add_argument('--luid', help='the LUID that was queried')
    p.add_argument('--embedded', action='store_true', help='embedded copy: compare datatype only')
    p.add_argument('--full', action='store_true', help='the results hold the full field list (no fieldNames)')
    p.add_argument('--date', help='YYYY-MM-DD (default: today)')
    p.set_defaults(func=cmd_ground)

    p = sub.add_parser('render', help='write the record into Resources/ and the standalone copy')
    p.add_argument('--record', required=True)
    p.add_argument('--workspace', help='app workspace (writes blocks in Resources/*.md and Resources/build-metadata.json)')
    p.add_argument('--standalone-dir', help='folder for "[App Name] - Build Record.md" and "[App Name] - build-metadata.json"')
    p.set_defaults(func=cmd_render)

    p = sub.add_parser('validate', help='run Validation checks 1-7')
    p.add_argument('--record', required=True)
    p.add_argument('--build-md', required=True)
    p.add_argument('--extract', help="this session's extraction (checks 3 and 5)")
    p.add_argument('--workspace', help='app workspace whose Resources/ copy must match (check 7)')
    p.add_argument('--narrative-only', action='store_true')
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser('frame', help='print a Resume, Handoff or Governance answer')
    p.add_argument('--record', required=True)
    p.add_argument('--frame', default='resume', choices=('resume', 'handoff', 'governance'))
    p.add_argument('--extract', help='fresh extraction, for the hash comparison')
    p.add_argument('--rebuilt', action='store_true', help='the record was rebuilt in this session')
    p.add_argument('--build-md', help="the record document, for a record another session wrote (read only)")
    p.set_defaults(func=cmd_frame)

    p = sub.add_parser('prefs', help='count or add rules in Resources/Agent/BusinessPreferences.md')
    p.add_argument('--workspace', required=True)
    p.add_argument('--add', help='one short rule the user stated, as its heading text')
    p.add_argument('--confirmed', action='store_true', help='the user said yes to this exact rule')
    p.set_defaults(func=cmd_prefs)

    p = sub.add_parser('unpack', help='write the record embedded in a .twbx to a folder')
    p.add_argument('--extract', required=True, help='output of extract_twb_metadata.py twb on the .twbx')
    p.add_argument('--out-dir', required=True)
    p.set_defaults(func=cmd_unpack)

    args = parser.parse_args()
    try:
        args.func(args)
    except BrokenPipeError:
        sys.stderr.close()  # the reader stopped early (for example `| head`); nothing went wrong
    except InputError as error:
        fail(str(error))
    except OSError as error:
        fail(f'{error.strerror or error}' + (f': {os.path.basename(str(error.filename))}' if error.filename else ''))
    except (KeyError, TypeError, AttributeError, ValueError, IndexError) as error:
        fail(f'the input does not have the expected shape ({type(error).__name__}: {error})')


if __name__ == '__main__':
    main()
