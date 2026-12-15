#!/usr/bin/env python3
"""
Helper for the tableau-data-app-build-record skill. Standard library only.

Subcommands
  twb <path> [--out FILE]      Read a Tableau data app (a .twbx file, a .twb file, or an
                               unpacked workspace folder) and print JSON metadata: datasources,
                               fields, calculations, parameters, worksheets, packages, declared
                               origins, a secret scan of Packages/, the business-preference count,
                               and any build record already in Resources/ (or, for apps built before
                               1.8.0, Resources/.agents/build-record/).
  redact <input> [--out FILE]  Replace secrets, connection strings, emails and local user names in
                               a text file with placeholders. Prints the cleaned text (or writes
                               --out) and the per-category counts on stderr.
  check <file> [<file> ...]    Scan files for the same patterns and exit 1 if any are found. Use it
                               as the final gate on the record document and build-metadata.json.

Safety
  * A .twbx is read in memory, never extracted, so archive paths cannot write to disk.
  * Nothing is executed from the input. Run with: python3 -I extract_twb_metadata.py ...
  * Credential values, data source host names and absolute local paths are never written to the
    output. Only the presence of credential attributes is reported.
  * Input limits: .twb 50 MB; embedded JSON and scanned files 5 MB and 2 MB; text for redact and
    check 5 MB.
"""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import zipfile
import zlib
import xml.etree.ElementTree as ET

MAX_XML_BYTES = 50 * 1024 * 1024
MAX_JSON_BYTES = 5 * 1024 * 1024
MAX_SCAN_BYTES = 2 * 1024 * 1024
MAX_TEXT_BYTES = 5 * 1024 * 1024
MAX_BUILD_MD_BYTES = 200 * 1024
SCAN_EXTENSIONS = ('.js', '.mjs', '.html', '.htm', '.css', '.json', '.trex', '.md', '.txt', '.xml')
SKIP_DIRS = {'.git', '__MACOSX', 'node_modules'}
CREDENTIAL_ATTRS = ('username', 'password', 'authentication-token', 'oauth-token', 'access-token')
RECORD_DIR = 'Resources/.agents/build-record/'   # the record's folder before 1.8.0 (now hidden, so not packed)
RECORD_JSON = 'Resources/build-metadata.json'
RECORD_DOCS = ('SPEC.md', 'DESIGN.md', 'DATA-CONTRACT.md', 'CHANGELOG.md')
PREFS_FILE = 'Resources/Agent/BusinessPreferences.md'
BLOCK_START = '<!-- build-record:start (written by the tableau-data-app-build-record skill; edit outside these markers) -->'
BLOCK_END = '<!-- build-record:end -->'
BLOCK = re.compile(r'<!-- build-record:start[^>]*-->\n?(.*?)\n?<!-- build-record:end -->', re.S)

# Matches fieldCaption: "X", 'fieldCaption': 'X', "fieldCaption": `X`
FIELD_CAPTION = re.compile(r'''['"]?fieldCaption['"]?\s*:\s*(['"`])((?:(?!\1).)+)\1''')
# A fieldCaption inside an object that also has a calculation key is an ad hoc calculation alias.
CALC_KEY = re.compile(r'''['"]?calculation['"]?\s*:''')
# Heuristic hints of data hardcoded in a script: arrays of 20+ small objects or 50+ short values.
INLINE_DATA = [
    ('object-array', re.compile(r'\[\s*(?:\{[^{}]{0,300}\}\s*,\s*){20,}')),
    ('value-array', re.compile(r'''\[(?:\s*(?:-?\d+(?:\.\d+)?|"[^"\n]{0,60}"|'[^'\n]{0,60}')\s*,){50,}''')),
]

PLACEHOLDER = re.compile(
    r'^(?:null|none|undefined|true|false|string|example|sample|changeme|replace|dummy|xxx+|\*{3,}|needed|required|optional|refresh|empty|hidden|masked|omitted|removed|stored|managed|rotated|supplied|provided)[.:]?$'
    r'|^\[redacted[_a-z]*\][.)]*$|your[_-]|placeholder|^<.*>$|^\$\{.*\}$|^\{\{.*\}\}$',
    re.IGNORECASE)

# Order matters: connection strings and URL credentials are replaced before the email pattern runs.
PATTERNS = [
    ('connection-string',
     re.compile(r'''(?i)\b(?:jdbc:[a-z0-9]+|postgres(?:ql)?|mysql|mariadb|mssql|sqlserver|oracle|mongodb(?:\+srv)?|'''
                r'''redshift|snowflake|redis|amqps?|ftps?|sftp)://[^\s'"<>)]+'''),
     '[REDACTED_CONNECTION_STRING]'),
    ('url-credentials', re.compile(r'(?<=://)[^/\s:@]+:[^/\s@]+(?=@)'), '[REDACTED]'),
    ('private-key', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)'),
     '[REDACTED_PRIVATE_KEY]'),
    ('jwt', re.compile(r'\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}'), '[REDACTED_JWT]'),
    ('bearer-token', re.compile(r'(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{16,}'), 'Bearer [REDACTED]'),
    ('basic-auth', re.compile(r'(?i)\bbasic\s+[A-Za-z0-9+/=]{16,}'), 'Basic [REDACTED]'),
    ('provider-key',
     re.compile(r'\b(?:sk-[A-Za-z0-9_-]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}'
                r'|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,})\b'), '[REDACTED_KEY]'),
    # The key must END in a secret word (optionally followed by key/value/id/str/string), so words
    # such as "tokenizer" do not match. The key prefix is capped to keep matching linear.
    ('key-value-secret',
     re.compile(r'''(?i)(?<![\w-])([\w-]{0,64}(?:api[_-]?key|secret|token|password|passwd|pwd)(?:[_-]?(?:access|key|value|id|str|string))*)'''
                r'''(?![\w-])(["']?\s*[:=]\s*)(["']?)([^\s'",;<>)`]{6,})(["']?)'''),
     None),
    # Keyword-style connection strings: Server=db.example;  Host=...;  Data Source=...;  host: db.example
    ('connection-host',
     re.compile(r'''(?i)\b((?:server|host(?:name)?|data source)\s*(?:=\s*|:\s*(?=[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)))([^;\s'"]+)'''),
     None),
    ('email', re.compile(r'(?<![\w.%+-])[A-Za-z0-9._%+-]+@(?!example\.(?:com|org)\b)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}'),
     '[EMAIL]'),
    # Only when the path starts a token (start, whitespace, quote, or drive letter), so URLs such as
    # https://example.com/home/dashboard are left alone.
    ('local-user-path',
     re.compile(r'''(?i)((?:(?<![\w./:-])[A-Z]:\\{1,2}Users\\{1,2}|(?<![\w.:-])/Users/|(?<![\w.:-])/home/))([^\\/\s'"]+)'''),
     None),
]


def redact_text(text):
    """Return (clean_text, counts)."""
    counts = {}

    def bump(name):
        counts[name] = counts.get(name, 0) + 1

    for name, pattern, replacement in PATTERNS:
        if name == 'key-value-secret':
            def kv(match, name=name):
                if PLACEHOLDER.search(match.group(4)):
                    return match.group(0)
                bump(name)
                return f'{match.group(1)}{match.group(2)}{match.group(3)}[REDACTED]{match.group(5)}'
            text = pattern.sub(kv, text)
        elif name == 'connection-host':
            def host(match, name=name):
                if match.group(2) == '[REDACTED_HOST]':
                    return match.group(0)
                before = match.string[max(0, match.start() - 8):match.start()]
                if re.search(r'\b(?:var|let|const)\s+$', before) or '(' in match.group(2) \
                        or re.match(r'(?:window|location|document|this|self|url|new)\b', match.group(2)):
                    return match.group(0)  # JavaScript code, not a connection string
                bump(name)
                return f'{match.group(1)}[REDACTED_HOST]'
            text = pattern.sub(host, text)
        elif name == 'local-user-path':
            def path(match, name=name):
                if match.group(2) == '[USER]':
                    return match.group(0)
                bump(name)
                return f'{match.group(1)}[USER]'
            text = pattern.sub(path, text)
        else:
            def plain(match, name=name, replacement=replacement):
                bump(name)
                return replacement
            text = pattern.sub(plain, text)
    return text, counts


def scan_text(text):
    return redact_text(text)[1]


def clean(value):
    """Redact a string value that goes into the output."""
    if value is None:
        return None
    return redact_text(value)[0]


def clean_tree(value):
    """Redact every string inside parsed JSON."""
    if isinstance(value, str):
        return clean(value)
    if isinstance(value, list):
        return [clean_tree(v) for v in value]
    if isinstance(value, dict):
        return {k: clean_tree(v) for k, v in value.items()}
    return value


def fail(message):
    print(f'error: {message}', file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------- file sources

class ZipSource:
    def __init__(self, path):
        try:
            self.zip = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError) as error:
            fail(f'Could not open {path} as a zip archive: {error}')
        self.index = {}
        for info in self.zip.infolist():
            name = info.filename.replace('\\', '/')
            if info.is_dir() or name.startswith('/') or '..' in name.split('/'):
                continue
            self.index[name] = info

    def names(self):
        return sorted(self.index)

    def size(self, name):
        return self.index[name].file_size

    def head(self, name, n):
        try:
            with self.zip.open(self.index[name]) as handle:
                return handle.read(n)
        except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, OSError):
            return None

    def read(self, name, limit):
        info = self.index[name]
        if info.file_size > limit:
            return None
        # Read at most limit + 1 bytes: the size in the header is not trusted.
        try:
            with self.zip.open(info) as handle:
                data = handle.read(limit + 1)
        except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, OSError) as error:
            fail(f'Could not read {name} from the archive: {error}')
        if len(data) > limit:
            return None
        return data


class DirSource:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.paths = {}
        for base, dirs, files in os.walk(self.root):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
            for name in sorted(files):
                full = os.path.join(base, name)
                if os.path.islink(full):
                    continue
                rel = os.path.relpath(full, self.root).replace(os.sep, '/')
                self.paths[rel] = full

    def names(self):
        return sorted(self.paths)

    def size(self, name):
        return os.path.getsize(self.paths[name])

    def head(self, name, n):
        with open(self.paths[name], 'rb') as handle:
            return handle.read(n)

    def read(self, name, limit):
        full = self.paths[name]
        if os.path.getsize(full) > limit:
            return None
        with open(full, 'rb') as handle:
            return handle.read()


class SingleFileSource:
    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path)

    def names(self):
        return [self.name]

    def size(self, name):
        return os.path.getsize(self.path)

    def head(self, name, n):
        with open(self.path, 'rb') as handle:
            return handle.read(n)

    def read(self, name, limit):
        if os.path.getsize(self.path) > limit:
            return None
        with open(self.path, 'rb') as handle:
            return handle.read()


def open_source(path):
    if not os.path.exists(path):
        fail(f'Path not found: {path}')
    if os.path.isdir(path):
        return DirSource(path)
    lower = path.lower()
    if lower.endswith('.twbx') or lower.endswith('.zip'):
        return ZipSource(path)
    if lower.endswith('.twb'):
        return SingleFileSource(path)
    fail(f'Unsupported input: {path} (expected a .twbx, a .twb, or a folder)')


# ---------------------------------------------------------------- twb parsing

def strip_brackets(name):
    if name is None:
        return None
    return re.sub(r'^\[|\]$', '', name)


def safe_data_path(directory, filename):
    """Keep a workbook-relative Data/ path; otherwise reduce to the file name."""
    if not filename:
        return None
    value = filename.replace('\\', '/')
    if directory:
        value = directory.replace('\\', '/').rstrip('/') + '/' + value
    index = value.find('Data/')
    if index != -1:
        return value[index:]
    return value.rsplit('/', 1)[-1]


def column_record(column, source):
    calc = column.find('calculation')
    record = {
        'name': strip_brackets(column.get('name')),
        'caption': clean(column.get('caption')),
        'datatype': column.get('datatype'),
        'role': column.get('role'),
        'type': column.get('type'),
        'hidden': column.get('hidden') == 'true',
        'source': source,
    }
    # Bins and groups carry a calculation element without a formula; they stay ordinary fields.
    if calc is not None and calc.get('formula'):
        record['formula'] = clean(calc.get('formula'))
        record['calculationClass'] = calc.get('class')
    if column.get('param-domain-type'):
        record['paramDomainType'] = column.get('param-domain-type')
    return record


def metadata_record_fields(ds):
    """Fields written as <metadata-record class='column'> by the data app wiring script."""
    found = {}
    for record in ds.iter('metadata-record'):
        if record.get('class') != 'column':
            continue
        local = record.findtext('local-name') or record.findtext('remote-name')
        name = strip_brackets(local)
        if not name or name in found:
            continue
        role = None
        for attribute in record.iter('attribute'):
            if attribute.get('name') == 'role':
                role = {'0': 'dimension', '1': 'measure'}.get((attribute.text or '').strip())
        found[name] = {
            'name': name, 'caption': None, 'datatype': record.findtext('local-type'),
            'role': role, 'type': None, 'hidden': False, 'source': 'metadata-record',
        }
    return found


def parse_twb(xml_bytes):
    if len(xml_bytes) > MAX_XML_BYTES:
        fail('The .twb is larger than 50 MB; refusing to parse it.')
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as error:
        fail(f'Could not parse the .twb XML: {error}')

    top = root.find('datasources')
    datasources, parameters = [], []
    used_by_name = {}
    for dependency in root.iter('datasource-dependencies'):
        owner = dependency.get('datasource')
        used = used_by_name.setdefault(owner, {'columns': {}, 'instances': set()})
        for column in dependency.findall('column'):
            name = strip_brackets(column.get('name'))
            if name:
                used['columns'][name] = column_record(column, 'worksheet-dependency')
        for instance in dependency.findall('column-instance'):
            name = strip_brackets(instance.get('column'))
            if name:
                used['instances'].add(name)

    for ds in (top.findall('datasource') if top is not None else []):
        name = ds.get('name')
        caption = clean(ds.get('caption')) or name
        columns = [column_record(c, 'datasource') for c in ds.findall('column') if c.get('name')]

        if name == 'Parameters':
            # Parameter values are data (they can hold people's or account names): record the
            # number of allowed values, never the values or the current value.
            parameters = []
            for element in ds.findall('column'):
                if not element.get('name'):
                    continue
                members = element.findall('.//member')
                parameters.append({
                    'name': strip_brackets(element.get('name')),
                    'caption': clean(element.get('caption')),
                    'datatype': element.get('datatype'),
                    'role': element.get('role'),
                    'paramDomainType': element.get('param-domain-type'),
                    'allowedValueCount': len(members) if members else None,
                })
            continue

        connections = list(ds.iter('connection'))
        classes = sorted({c.get('class') for c in connections if c.get('class')})
        files = sorted({p for p in (safe_data_path(c.get('directory'), c.get('filename')) for c in connections) if p})
        if 'sqlproxy' in classes:
            kind = 'published'
        elif files:
            kind = 'embedded-file'
        elif connections:
            kind = 'embedded'
        else:
            kind = 'unknown'

        location = ds.find('repository-location')
        repository_id = location.get('id') if location is not None else None
        if repository_id is None:
            for c in connections:
                if c.get('class') == 'sqlproxy' and c.get('dbname'):
                    repository_id = c.get('dbname')
                    break

        # Connections inside a disabled extract are not live credentials.
        disabled = {id(c) for ext in ds.iter('extract') if ext.get('enabled') == 'false' for c in ext.iter('connection')}
        credential_attrs = sorted({a for c in connections if id(c) not in disabled for a in CREDENTIAL_ATTRS if c.get(a)})
        used = used_by_name.get(name, {'columns': {}, 'instances': set()})
        known = {c['name'] for c in columns}
        for extra_name, extra in used['columns'].items():
            if extra_name not in known:
                columns.append(extra)
                known.add(extra_name)
        for extra_name, extra in metadata_record_fields(ds).items():
            if extra_name not in known:
                columns.append(extra)
                known.add(extra_name)
        by_name = {c['name']: c for c in columns}
        dependency_names = used['instances'] | set(used['columns'])
        # Use the caption when there is one: get-datasource-metadata matches fieldNames by caption.
        dependency_fields = sorted({(by_name[n].get('caption') or n) if n in by_name else n
                                    for n in dependency_names if n})

        datasources.append({
            'internalName': name,
            'caption': caption,
            'kind': kind,
            'connectionClasses': classes,
            'repositoryId': clean(repository_id),
            'site': clean(location.get('site')) if location is not None else None,
            'dataFiles': files,
            'serverHostRecorded': False,
            'credentialAttributesPresent': credential_attrs,
            'fieldCount': len(columns),
            'dependencyFields': dependency_fields,
            'queriedFields': [],
            'usedFields': dependency_fields,
            'fields': [c for c in columns if 'formula' not in c],
            'calculations': [c for c in columns if 'formula' in c],
        })

    worksheets = sorted(w.get('name') for w in root.iter('worksheet') if w.get('name'))
    dashboards = sorted(d.get('name') for d in root.iter('dashboard') if d.get('name'))
    return {
        'workbookVersion': root.get('version'),
        'datasources': datasources,
        'parameters': parameters,
        'worksheets': sorted(set(worksheets)),
        'dashboards': sorted(set(dashboards)),
    }


def read_json(source, name):
    data = source.read(name, MAX_JSON_BYTES)
    if data is None:
        return None, 'file larger than 5 MB'
    try:
        return json.loads(data.decode('utf-8')), None
    except (UnicodeDecodeError, ValueError) as error:
        return None, f'not valid JSON: {error}'


IDENT = r'[A-Za-z_$][\w$]*'
CAPTION_KEY = re.compile(r"""['"]?fieldCaption['"]?\s*:\s*""")
STRING_AT = re.compile(r"""(['"`])((?:\\.|(?!\1)[^\\\n])*)\1""")
MEMBER_AT = re.compile(r"""(%s)\s*(?:\.\s*(%s)|\[\s*(['"])([^'"]+)\3\s*\])""" % (IDENT, IDENT))
IDENT_AT = re.compile(IDENT)
MAP_DEF = re.compile(r"""\b(?:const|let|var)\s+(%s)\s*=\s*(?:Object\.freeze\(\s*)?\{""" % IDENT)
MAP_PAIR = re.compile(r"""(?:(['"])([^'"]+)\1|(%s))\s*:\s*(['"`])((?:(?!\4)[^\\\n])*)\4\s*(?:,|$)""" % IDENT)
FUNC_DEF = re.compile(r"""\bfunction\s+(%s)\s*\(([^)]*)\)\s*\{""" % IDENT)
ARROW_DEF = re.compile(r"""\b(?:const|let|var)\s+(%s)\s*=\s*(?:function\s*)?\(([^)]*)\)\s*(?:=>\s*)?\(?\s*\{""" % IDENT)
# Personal-data hints: contact and identity words on their own, or a "name" tied to a person word.
PERSONAL_FIELD = re.compile(
    r'(?i)(?:^|[\s_\-./])(email|e-mail|phone|mobile|address|street|postcode|zip|profile|birth|dob|ssn|passport|gender)(?:$|[\s_\-./])'
    r'|(?:owner|user|employee|manager|mgr|volunteer|runner|contact|customer|person|rep|agent|leader|engineer|member|patient|student|first|last|full)[\s_\-./]*(?:name|nm)\b'
    r'|\bname[\s_]+of[\s_]+(?:volunteer|person|employee|user|owner|contact|customer|runner|member|patient|student)\b')


def strip_js_comments(code):
    """Remove // and /* */ comments outside string literals (regex literals are not special-cased)."""
    out, i, n, quote = [], 0, len(code), None
    while i < n:
        ch = code[i]
        if quote:
            out.append(ch)
            if ch == '\\' and i + 1 < n:
                out.append(code[i + 1]); i += 2; continue
            if ch == quote:
                quote = None
            i += 1; continue
        if ch in '\'"`':
            quote = ch; out.append(ch); i += 1; continue
        if code.startswith('//', i):
            j = code.find('\n', i)
            i = n if j == -1 else j
            continue
        if code.startswith('/*', i):
            j = code.find('*/', i + 2)
            i = n if j == -1 else j + 2
            continue
        out.append(ch); i += 1
    return ''.join(out)


def matching_end(code, start, open_ch, close_ch, cap=6000):
    """Index of the bracket that closes the one just before `start`."""
    depth, quote, i, end = 1, None, start, min(len(code), start + cap)
    while i < end:
        ch = code[i]
        if quote:
            if ch == '\\':
                i += 2; continue
            if ch == quote:
                quote = None
        elif ch in '\'"`':
            quote = ch
        elif ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return end


def split_args(text):
    args, depth, quote, cur = [], 0, None, []
    for ch in text:
        if quote:
            cur.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in '\'"`':
            quote = ch
        elif ch in '([{':
            depth += 1
        elif ch in ')]}':
            depth -= 1
        elif ch == ',' and depth == 0:
            args.append(''.join(cur).strip()); cur = []; continue
        cur.append(ch)
    if ''.join(cur).strip():
        args.append(''.join(cur).strip())
    return args


def resolve_caption(expr, maps):
    """A string literal, or MAP.key / MAP['key'] for a map of string literals; else None."""
    expr = expr.strip()
    m = STRING_AT.match(expr)
    if m and m.end() == len(expr):
        return None if '${' in m.group(2) else m.group(2)
    m = MEMBER_AT.match(expr)
    if m and m.end() == len(expr):
        return maps.get(m.group(1), {}).get(m.group(2) or m.group(4))
    return None


CALC_VALUE = re.compile(r"""['"]?calculation['"]?\s*:\s*""")


def calculation_formula(obj, maps):
    """The formula of an ad hoc calculation object: a string literal or a constant-map entry."""
    m = CALC_VALUE.search(obj)
    if not m:
        return None
    tail = obj[m.end():m.end() + 2000]
    lit = STRING_AT.match(tail)
    if lit:
        if '${' in lit.group(2):
            return None
        # 'IF ' + 'x' joins literals; 'IF ' + helper() is built at run time and is not followed.
        parts, pos = [lit.group(2)], lit.end()
        while True:
            plus = re.match(r'\s*\+\s*', tail[pos:])
            if not plus:
                break
            nxt = STRING_AT.match(tail, pos + plus.end())
            if not nxt or '${' in nxt.group(2):
                return None
            parts.append(nxt.group(2))
            pos = nxt.end()
        return ''.join(parts)
    mem = MEMBER_AT.match(tail)
    if mem:
        return maps.get(mem.group(1), {}).get(mem.group(2) or mem.group(4))
    return None


def scan_field_captions(code):
    """Return (captions, ad hoc aliases, unresolved count, ad hoc calculations) for VDS query fields.

    Works on comment-free code. Ad hoc calculations are returned as (alias, formula) pairs.

    Follows three patterns: a literal (fieldCaption: 'Sales'), a constant map
    (var F = {sales: 'Sales'}; fieldCaption: F.sales), and a helper function whose parameter is
    the caption (function dim(c) { return {fieldCaption: c}; } ... dim('Sales') or dim(F.sales)).
    Anything else (variables, templates, computed names) is counted as unresolved.
    """
    maps = {}
    for m in MAP_DEF.finditer(code):
        body = code[m.end():matching_end(code, m.end(), '{', '}')]
        if '{' in body:
            continue
        pairs = {(p.group(2) or p.group(3)): p.group(5) for p in MAP_PAIR.finditer(body)}
        if pairs:
            maps.setdefault(m.group(1), {}).update(pairs)
    helpers, ranges = {}, []
    for rx in (FUNC_DEF, ARROW_DEF):
        for m in rx.finditer(code):
            params = [p.strip().split('=')[0].strip() for p in m.group(2).split(',') if p.strip()]
            end = matching_end(code, m.end(), '{', '}')
            body = code[m.end():end]
            for k in CAPTION_KEY.finditer(body):
                ident = IDENT_AT.match(body, k.end())
                if ident and ident.group(0) in params and not re.match(r'\s*[.\[(]', body[ident.end():]):
                    calc_index = None
                    cm = CALC_VALUE.search(body)
                    if cm:
                        cident = IDENT_AT.match(body, cm.end())
                        if cident and cident.group(0) in params:
                            calc_index = params.index(cident.group(0))
                    helpers[m.group(1)] = (params.index(ident.group(0)), CALC_KEY.search(body) is not None, calc_index)
                    ranges.append((m.end(), end, set(params)))
                    break
    found, aliases, unresolved, adhoc = set(), set(), 0, []
    for k in CAPTION_KEY.finditer(code):
        pos = k.end()
        ident = IDENT_AT.match(code, pos)
        if ident and any(a <= pos < b and ident.group(0) in ps for a, b, ps in ranges) \
                and not re.match(r'\s*[.\[(]', code[ident.end():]):
            continue  # a helper's parameter: resolved at the call sites below
        tail = code[pos:pos + 400]
        lit, mem = STRING_AT.match(tail), MEMBER_AT.match(tail)
        if lit:
            caption, stop = (None if '${' in lit.group(2) else lit.group(2)), pos + lit.end()
            if re.match(r'\s*\+', code[stop:stop + 40]):
                caption = None  # a caption built by concatenation is not followed
        elif mem:
            caption, stop = maps.get(mem.group(1), {}).get(mem.group(2) or mem.group(4)), pos + mem.end()
        else:
            caption, stop = None, pos
        if caption is None:
            unresolved += 1
            continue
        obj = object_around(code, k.start(), stop)
        if CALC_KEY.search(obj):
            aliases.add(caption)
            formula = calculation_formula(obj, maps)
            if formula is None:
                unresolved += 1
            adhoc.append((caption, formula))
        else:
            found.add(caption)
    for name, (index, is_calc, calc_index) in helpers.items():
        for call in re.finditer(r'(?<![\w$.])%s\s*\(' % re.escape(name), code):
            if re.search(r'function\s*$', code[max(0, call.start() - 12):call.start()]):
                continue
            args = split_args(code[call.end():matching_end(code, call.end(), '(', ')')])
            caption = resolve_caption(args[index], maps) if index < len(args) else None
            if caption is None:
                unresolved += 1
                continue
            if is_calc:
                aliases.add(caption)
                formula = resolve_caption(args[calc_index], maps) \
                    if calc_index is not None and calc_index < len(args) else None
                if formula is None:
                    unresolved += 1
                adhoc.append((caption, formula))
            else:
                found.add(caption)
    return found, aliases, unresolved, adhoc


def sort_key(item):
    return tuple('' if x is None else str(x) for x in item)


def object_around(text, start, end):
    left = text.rfind('{', max(0, start - 300), start)
    right = text.find('}', end, end + 600)
    return text[left:right] if left != -1 and right != -1 else ''


def app_hash(source, names):
    """Hash of every non-vendored file under Packages/, so any app code change shows."""
    digest = hashlib.sha256()
    for name in names:
        base = name.lower().rsplit('/', 1)[-1]
        if not name.startswith('Packages/') or '.min.' in base or base.startswith('tableau.extensions.'):
            continue
        data = source.read(name, MAX_SCAN_BYTES)
        digest.update(name.encode('utf-8') + b'\0')
        digest.update((data if data is not None else f'size:{source.size(name)}'.encode()) + b'\0')
    return digest.hexdigest()


def facts_hash(result):
    """Hash of the facts only, so a re-saved but unchanged workbook still matches."""
    facts = {
        'datasources': [
            {'caption': d['caption'], 'kind': d['kind'], 'repositoryId': d['repositoryId'],
             'fields': sorted(((f['name'], f['caption'], f['datatype'], f['role']) for f in d['fields']), key=sort_key),
             'calculations': sorted(((c['name'], c.get('formula')) for c in d['calculations']), key=sort_key),
             'queriedFields': d['queriedFields']}
            for d in sorted(result['datasources'], key=lambda d: d['caption'] or '')],
        'unattributedQueryFields': result.get('unattributedQueryFields', []),
        'parameters': sorted(((p.get('name'), p.get('datatype'), p.get('paramDomainType'), p.get('allowedValueCount')) for p in result['parameters']), key=sort_key),
        'origins': sorted(o for p in result.get('packages', []) for o in p.get('requestedOrigins', [])),
    }
    return hashlib.sha256(json.dumps(facts, sort_keys=True, default=str).encode('utf-8')).hexdigest()


def analyze(path):
    source = open_source(path)
    names = source.names()

    twb_names = [n for n in names if n.lower().endswith('.twb')]
    if not twb_names:
        fail('No .twb file found in the input.')
    twb_names.sort(key=lambda n: (n.count('/'), n))
    twb_name = twb_names[0]
    twb_bytes = source.read(twb_name, MAX_XML_BYTES)
    if twb_bytes is None:
        fail('The .twb is larger than 50 MB; refusing to read it.')

    result = parse_twb(twb_bytes)
    result['twbFile'] = twb_name
    result['twbSha256'] = hashlib.sha256(twb_bytes).hexdigest()
    result['extractedBy'] = 'extract_twb_metadata.py'

    packages = []
    for name in names:
        parts = name.split('/')
        if len(parts) == 3 and parts[0] == 'Packages' and parts[2] == 'manifest.json':
            manifest, error = read_json(source, name)
            entry = {'packageDir': parts[1], 'trexFiles': sorted(
                n.split('/')[-1] for n in names
                if n.startswith(f'Packages/{parts[1]}/extensions/') and n.endswith('.trex'))}
            if isinstance(manifest, dict):
                for key in ('id', 'name', 'version'):
                    if key in manifest:
                        entry[key] = clean(str(manifest[key]))
                origins = manifest.get('requestedOrigins')
                entry['requestedOrigins'] = [clean(o) for o in origins.split()] if isinstance(origins, str) else []
                entry['requestedOriginsShape'] = type(origins).__name__ if origins is not None else 'absent'
            else:
                entry['manifestError'] = error
            packages.append(entry)
    result['packages'] = packages
    result['appSha256'] = app_hash(source, names)

    findings, scanned, skipped, not_scanned = [], 0, [], []
    queried, aliases, inline, unresolved, adhoc_calcs = set(), set(), [], [], []
    for name in names:
        lower = name.lower()
        if not name.startswith('Packages/') or not lower.endswith(SCAN_EXTENSIONS):
            continue
        base = lower.rsplit('/', 1)[-1]
        if '.min.' in base or base.startswith('tableau.extensions.'):
            not_scanned.append({'file': clean(name), 'reason': 'vendored or minified'})
            continue
        data = source.read(name, MAX_SCAN_BYTES)
        if data is None:
            skipped.append({'file': clean(name), 'bytes': source.size(name)})
            continue
        scanned += 1
        text = data.decode('utf-8', errors='replace')
        for category, count in sorted(scan_text(text).items()):
            personal = category in ('email', 'local-user-path')
            if personal and lower.endswith('.trex'):
                continue  # the extension manifest carries an author email by design
            findings.append({'file': clean(name), 'category': category,
                             'kind': 'personal' if personal else 'secret', 'count': count})
        if '/content/' in name and lower.endswith(('.js', '.mjs', '.html', '.htm')):
            code = strip_js_comments(text)
            found, found_aliases, unresolved_count, adhoc = scan_field_captions(code)
            seen = {(a['alias'], a['formula']) for a in adhoc_calcs}
            for alias, formula in adhoc:
                key = (clean(alias), clean(formula) if formula is not None else None)
                if key not in seen:
                    seen.add(key)
                    adhoc_calcs.append({'file': clean(name), 'alias': key[0], 'formula': key[1]})
            queried |= {clean(c) for c in found}
            aliases |= {clean(c) for c in found_aliases}
            if unresolved_count:
                unresolved.append({'file': clean(name), 'count': unresolved_count})
            for label, pattern in INLINE_DATA:
                count = len(pattern.findall(code))
                if count:
                    inline.append({'file': clean(name), 'kind': label, 'count': count})
    result['secretScan'] = {'filesScanned': scanned, 'findings': findings, 'skipped': skipped,
                            'notScanned': not_scanned}
    result['adHocCalculationAliases'] = sorted(aliases)
    result['adHocCalculations'] = adhoc_calcs
    result['inlineDataHints'] = inline
    result['unresolvedFieldCaptions'] = unresolved

    # A data app builds its own query in app.js, so the worksheet usually declares few or no
    # fields. Attribute each queried field caption to the datasources that hold a field of that
    # name or caption. Queries built from variables are not followed.
    attributed = set()
    for ds in result['datasources']:
        known = {f['name'] for f in ds['fields'] + ds['calculations']}
        known |= {f['caption'] for f in ds['fields'] + ds['calculations'] if f.get('caption')}
        hits = sorted(c for c in queried if c in known)
        attributed |= set(hits)
        ds['queriedFields'] = hits
        ds['usedFields'] = sorted(set(ds['dependencyFields']) | set(hits))
        ds['personalDataFieldHints'] = sorted({(f.get('caption') or f['name']) for f in ds['fields']
                                               if PERSONAL_FIELD.search(f.get('caption') or f['name'])})
    result['unattributedQueryFields'] = sorted(queried - attributed)
    # Computed last, so a change to the queries in app.js changes the facts hash too.
    result['factsSha256'] = facts_hash(result)

    result['embeddedRecord'] = embedded_record(source, names)
    result['dataFiles'] = [clean(n) for n in names if n.startswith('Data/') and not n.endswith('/.gitkeep')]
    result['unwiredColumns'] = unwired_columns(source, names, result['datasources'])
    return result


def join_record(title, parts):
    """The whole record as one document: its title, then the four parts in file order."""
    return '# ' + title + ' - Build Record\n\n' + '\n'.join(p.rstrip('\n') + '\n' for p in parts)


def record_block(text):
    """The text between the build-record markers in a Resources/ doc, or None."""
    found = BLOCK.findall(text or '')
    return found[0] if len(found) == 1 else None


def business_preferences(source, names):
    """How many rules Tableau Agent would read: one '# ' heading each, after any front matter."""
    if PREFS_FILE not in names:
        return {'present': False, 'rules': 0}
    data = source.read(PREFS_FILE, MAX_BUILD_MD_BYTES)
    if data is None:
        return {'present': True, 'rules': None, 'note': 'larger than 200 KB'}
    text = data.decode('utf-8', errors='replace')
    if text.startswith('---'):
        end = text.find('\n---', 3)
        text = text[end + 4:] if end != -1 else ''
    return {'present': True, 'rules': sum(1 for line in text.splitlines() if line.startswith('# '))}


def embedded_record(source, names):
    """The build record inside the workbook: Resources/ (1.8.0 and later) or Resources/.agents/build-record/."""
    record = {'present': False, 'layout': None, 'files': [], 'buildMetadata': None, 'buildMd': None, 'agentDocs': [],
              'businessPreferences': business_preferences(source, names)}
    docs = {}
    for doc in RECORD_DOCS:
        name = 'Resources/' + doc
        if name in names:
            data = source.read(name, MAX_BUILD_MD_BYTES)
            docs[doc] = data.decode('utf-8', errors='replace') if data is not None else None
    record['agentDocs'] = sorted(clean(n) for n in names if n.startswith('Resources/') and n.lower().endswith('.md')
                                 and not n.startswith(RECORD_DIR) and n != PREFS_FILE)
    if RECORD_JSON in names:
        record['present'], record['layout'] = True, 'resources'
        record['files'] = [RECORD_JSON] + ['Resources/' + d for d, text in docs.items() if record_block(text) is not None]
        metadata, error = read_json(source, RECORD_JSON)
        record['buildMetadata'] = clean_tree(metadata)
        if error:
            record['error'] = error
        blocks = [record_block(docs.get(d)) for d in RECORD_DOCS]
        if all(b is not None for b in blocks):
            title = (metadata or {}).get('app', {}).get('name') if isinstance(metadata, dict) else None
            record['buildMd'] = clean(join_record(title or 'Data App', blocks))
        else:
            record['buildMdMissing'] = [d for d, b in zip(RECORD_DOCS, blocks) if b is None]
        return record
    record['files'] = [n[len(RECORD_DIR):] for n in names if n.startswith(RECORD_DIR)]
    if RECORD_DIR + 'build-metadata.json' in names:
        record['layout'] = 'legacy'
        record['present'] = True
        metadata, error = read_json(source, RECORD_DIR + 'build-metadata.json')
        record['buildMetadata'] = clean_tree(metadata)
        if error:
            record['error'] = error
    record['buildMd'] = None
    if RECORD_DIR + 'BUILD.md' in names:
        md = source.read(RECORD_DIR + 'BUILD.md', MAX_BUILD_MD_BYTES)
        if md is None:
            record['buildMdSkipped'] = 'larger than 200 KB'
        else:
            record['buildMd'] = clean(md.decode('utf-8', errors='replace'))
    return record


def unwired_columns(source, names, datasources):
    """Header-row check of each embedded data file: columns that ship in the package unwired."""
    wired = set()
    for ds in datasources:
        for f in ds['fields'] + ds['calculations']:
            wired.add(f['name'])
            if f.get('caption'):
                wired.add(f['caption'])
    out = []
    for name in names:
        if not name.startswith('Data/') or name.endswith('/.gitkeep'):
            continue
        if not name.lower().endswith('.csv'):
            out.append({'file': clean(name), 'note': 'header not read (not a CSV file)'})
            continue
        data = source.head(name, 65536)
        if data is None:
            continue
        first = data.decode('utf-8-sig', errors='replace').splitlines()[:1]
        header = next(csv.reader(io.StringIO(first[0]))) if first else []
        unwired = [h.strip() for h in header if h.strip() and h.strip() not in wired]
        out.append({'file': clean(name), 'columns': len(header), 'unwired': len(unwired),
                    'personalDataHints': sorted({clean(h) for h in unwired if PERSONAL_FIELD.search(h)})})
    return out


# ---------------------------------------------------------------- commands

def dump(obj, out):
    text = json.dumps(obj, indent=2, ensure_ascii=False) + '\n'
    if out:
        with open(out, 'w', encoding='utf-8') as handle:
            handle.write(text)
        print(f'Wrote {out}', file=sys.stderr)
    else:
        sys.stdout.write(text)


def read_text_file(path):
    try:
        if os.path.getsize(path) > MAX_TEXT_BYTES:
            fail(f'{path} is larger than 5 MB; split it first.')
        with open(path, 'r', encoding='utf-8', errors='replace') as handle:
            return handle.read()
    except OSError as error:
        fail(f'Could not read {path}: {error}')


def cmd_twb(args):
    dump(analyze(args.path), args.out)


def cmd_redact(args):
    cleaned, counts = redact_text(read_text_file(args.input))
    if args.out:
        with open(args.out, 'w', encoding='utf-8') as handle:
            handle.write(cleaned)
        print(f'Wrote {args.out}', file=sys.stderr)
    else:
        sys.stdout.write(cleaned)
    print('redactions: ' + (json.dumps(counts, sort_keys=True) if counts else 'none'), file=sys.stderr)


def cmd_check(args):
    failed = False
    for path in args.files:
        counts = scan_text(read_text_file(path))
        if counts:
            failed = True
            print(f'FAIL {path}: ' + json.dumps(counts, sort_keys=True))
        else:
            print(f'ok   {path}')
    sys.exit(1 if failed else 0)


def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8')
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    twb = sub.add_parser('twb')
    twb.add_argument('path')
    twb.add_argument('--out')
    twb.set_defaults(func=cmd_twb)
    redact = sub.add_parser('redact')
    redact.add_argument('input')
    redact.add_argument('--out')
    redact.set_defaults(func=cmd_redact)
    check = sub.add_parser('check')
    check.add_argument('files', nargs='+')
    check.set_defaults(func=cmd_check)
    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
