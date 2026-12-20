#!/usr/bin/env node
// Checks a data app's code against its app-manifest.json before publishing: the literal view ids, query ids,
// datasource ids, state keys and state values passed to the library, the results a render callback reads, and that
// the app signals ready. Also checks that each manifest datasourceId names a datasource in the workspace's .twb.
// Parses only content/src/; third-party libraries belong in content/libs/.
//
// Usage: node check_app.mjs <workspace dir>
// Prints one line per finding as <file>:<line>:<col> <error|warning> <message>.
// Exit 0 when there are no errors (warnings allowed); 1 otherwise.

import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { parse } from './vendor/acorn.mjs';
import { describe, die, loadWorkspace } from './workspace.mjs';

const NOT_LITERAL = Symbol('not literal');

const workspace = process.argv[2];
if (!workspace || process.argv.length > 3) die('usage: check_app.mjs <workspace dir>');
const { content, manifest, lib, dialect } = await loadWorkspace(workspace);
try {
  lib.checkManifest(manifest, dialect, { debug: true });
} catch (e) {
  die(describe(e));
}

const views = new Map((manifest.views ?? []).map((v) => [v.id, v]));
const queries = new Set((manifest.queries ?? []).map((q) => q.id));
const datasources = new Set((manifest.datasources ?? []).map((d) => d.id));
const state = manifest.state ?? {};
const findings = [];
let signalsReady = false;
let createdIn;

function list(values) {
  const all = [...values];
  return all.length ? all.join(', ') : 'none';
}

function xmlAttr(tag, key) {
  const m = tag.match(new RegExp(`\\s${key}=(?:'([^']*)'|"([^"]*)")`));
  if (!m) return undefined;
  const entities = { apos: "'", quot: '"', lt: '<', gt: '>', amp: '&' };
  return (m[1] ?? m[2]).replace(/&(apos|quot|lt|gt|amp);/g, (_, e) => entities[e]);
}

// Maps each datasource name in the workspace's .twb to its caption; undefined when there isn't exactly one .twb.
function twbDatasources(dir) {
  const twbs = readdirSync(dir).filter((name) => name.endsWith('.twb'));
  if (twbs.length !== 1) return undefined;
  const names = new Map();
  for (const [tag] of readFileSync(join(dir, twbs[0]), 'utf8').matchAll(/<datasource\s[^>]*>/g)) {
    const name = xmlAttr(tag, 'name');
    if (name && name !== 'Parameters') names.set(name, xmlAttr(tag, 'caption'));
  }
  return { file: twbs[0], names };
}

function sourceFiles(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return sourceFiles(path);
    return /\.m?js$/.test(name) ? [path] : [];
  });
}

function children(node) {
  const out = [];
  for (const [key, value] of Object.entries(node)) {
    if (key === 'loc') continue;
    for (const child of Array.isArray(value) ? value : [value]) {
      if (child && typeof child.type === 'string') out.push(child);
    }
  }
  return out;
}

function walk(node, visit) {
  visit(node);
  for (const child of children(node)) walk(child, visit);
}

function literal(node) {
  if (!node) return NOT_LITERAL;
  switch (node.type) {
    case 'Literal':
      return node.regex || typeof node.value === 'bigint' ? NOT_LITERAL : node.value;
    case 'TemplateLiteral':
      return node.expressions.length ? NOT_LITERAL : node.quasis[0].value.cooked;
    case 'UnaryExpression': {
      const value = literal(node.argument);
      return node.operator === '-' && typeof value === 'number' ? -value : NOT_LITERAL;
    }
    case 'ArrayExpression': {
      const items = node.elements.map((e) => (e && e.type !== 'SpreadElement' ? literal(e) : NOT_LITERAL));
      return items.includes(NOT_LITERAL) ? NOT_LITERAL : items;
    }
    case 'ObjectExpression': {
      const out = {};
      for (const p of node.properties) {
        const key = propertyName(p);
        const value = key === undefined ? NOT_LITERAL : literal(p.value);
        if (value === NOT_LITERAL) return NOT_LITERAL;
        out[key] = value;
      }
      return out;
    }
    default:
      return NOT_LITERAL;
  }
}

function propertyName(p) {
  if (p.type !== 'Property' || p.computed) return undefined;
  return p.key.type === 'Identifier' ? p.key.name : typeof p.key.value === 'string' ? p.key.value : undefined;
}

function property(node, name) {
  if (node?.type !== 'ObjectExpression') return undefined;
  return node.properties.find((p) => propertyName(p) === name)?.value;
}

function unwrapCall(node) {
  const call = node?.type === 'AwaitExpression' ? node.argument : node;
  if (call?.type !== 'CallExpression') return undefined;
  const callee = call.callee;
  const name = callee.type === 'Identifier' ? callee.name : callee.type === 'MemberExpression' && !callee.computed ? callee.property.name : undefined;
  return name;
}

function checkFile(path) {
  const report = (node, level, message) =>
    findings.push({ where: `${relative(workspace, path)}:${node.loc.start.line}:${node.loc.start.column + 1}`, file: relative(workspace, path), line: node.loc.start.line, level, message });
  let ast;
  try {
    ast = parse(readFileSync(path, 'utf8'), { ecmaVersion: 'latest', sourceType: 'module', locations: true });
  } catch (e) {
    findings.push({ where: `${relative(workspace, path)}:${e.loc?.line ?? 1}:${(e.loc?.column ?? 0) + 1}`, file: relative(workspace, path), line: e.loc?.line ?? 1, level: 'error', message: `syntax error: ${e.message}` });
    return;
  }

  const apps = new Set(['app']);
  const functions = new Map();
  const transactions = new Set();
  walk(ast, (node) => {
    if (node.type === 'VariableDeclarator' && node.id.type === 'Identifier') {
      if (unwrapCall(node.init) === 'createDataApp') {
        apps.add(node.id.name);
        createdIn ??= path;
      }
      if (node.init?.type === 'ArrowFunctionExpression' || node.init?.type === 'FunctionExpression') functions.set(node.id.name, node.init);
    }
    if (node.type === 'AssignmentExpression' && node.left.type === 'Identifier' && unwrapCall(node.right) === 'createDataApp') {
      apps.add(node.left.name);
      createdIn ??= path;
    }
    if (node.type === 'FunctionDeclaration' && node.id) functions.set(node.id.name, node);
  });

  const isApp = (node) => node.type === 'Identifier' && apps.has(node.name);
  const isState = (node) =>
    (node.type === 'MemberExpression' && !node.computed && node.property.name === 'state' && isApp(node.object)) ||
    (node.type === 'Identifier' && transactions.has(node.name));

  const handleOf = (node, kind) =>
    node?.type === 'CallExpression' &&
    node.callee.type === 'MemberExpression' &&
    !node.callee.computed &&
    node.callee.property.name === kind &&
    (kind === 'key' ? isState(node.callee.object) : isApp(node.callee.object))
      ? node.arguments[0]
      : undefined;
  const handles = { view: new Map(), query: new Map(), key: new Map() };
  const handleId = (node, kind) => handleOf(node, kind) ?? (node?.type === 'Identifier' ? handles[kind].get(node.name) : undefined);

  walk(ast, (node) => {
    if (node.type === 'VariableDeclarator' && node.id.type === 'Identifier') {
      for (const kind of ['view', 'query', 'key']) {
        const id = handleOf(node.init, kind);
        if (id) handles[kind].set(node.id.name, id);
      }
    }
    if (node.type !== 'CallExpression' || node.callee.type !== 'MemberExpression' || node.callee.computed) return;
    const target = node.callee.object;
    if (isState(target) && node.callee.property.name === 'transaction') {
      const fn = node.arguments[0];
      if (fn?.params?.[0]?.type === 'Identifier') transactions.add(fn.params[0].name);
    }
  });

  function checkKey(node, name) {
    if (state[name]) return true;
    report(node, 'error', `state key "${name}" isn't declared in app-manifest.json (declared: ${list(Object.keys(state))})`);
    return false;
  }

  function checkValue(node, name) {
    const value = literal(node);
    if (value === NOT_LITERAL || value === undefined) return;
    const reason = lib.checkStateValue(state[name], value);
    if (reason) report(node, 'error', `state key "${name}": ${reason}`);
  }

  function checkValues(objectNode) {
    if (objectNode?.type !== 'ObjectExpression') return;
    for (const p of objectNode.properties) {
      const name = propertyName(p);
      if (name !== undefined && checkKey(p.key, name)) checkValue(p.value, name);
    }
  }

  function checkQueryId(node) {
    const id = literal(node);
    if (typeof id === 'string' && !queries.has(id)) report(node, 'error', `query "${id}" isn't declared in app-manifest.json (declared: ${list(queries)})`);
  }

  function checkViewId(node) {
    const id = literal(node);
    if (typeof id === 'string' && !views.has(id)) report(node, 'error', `view "${id}" isn't declared in app-manifest.json (declared: ${list(views.keys())})`);
  }

  function checkDatasourceId(node) {
    const id = literal(node);
    if (typeof id === 'string' && !datasources.has(id)) report(node, 'error', `datasource "${id}" isn't declared in app-manifest.json (declared: ${list(datasources)})`);
  }

  function checkRender(viewNode, callback) {
    const id = literal(viewNode);
    const view = typeof id === 'string' ? views.get(id) : undefined;
    if (!view) return;
    const fn = callback?.type === 'Identifier' ? functions.get(callback.name) : callback;
    const pattern = fn?.params?.[0];
    if (pattern?.type !== 'ObjectPattern') return;
    const drawn = view.queries ?? [];
    for (const p of pattern.properties) {
      const name = propertyName(p);
      if (name === undefined || drawn.includes(name)) continue;
      const hint = (view.onDemand ?? []).includes(name) ? `; "${name}" is onDemand, so run it with app.query(\"${name}\").run()` : '';
      report(p.key, 'error', `view("${id}").render reads "${name}", but the view's queries are ${list(drawn)}${hint}`);
    }
  }

  const isStateWrite = (node) =>
    node.type === 'CallExpression' &&
    node.callee.type === 'MemberExpression' &&
    !node.callee.computed &&
    ['set', 'unset'].includes(node.callee.property.name) &&
    (isState(node.callee.object) || handleId(node.callee.object, 'key') !== undefined);
  const handlerOf = (node) => (node?.type === 'Identifier' ? functions.get(node.name) : node);
  const continuous = [];
  walk(ast, (node) => {
    if (node.type === 'CallExpression' && node.callee.type === 'MemberExpression' && !node.callee.computed) {
      const method = node.callee.property.name;
      const event = literal(node.arguments[0]);
      if ((method === 'addEventListener' || method === 'on') && CONTINUOUS_EVENTS.includes(event)) continuous.push([event, handlerOf(node.arguments[1])]);
    }
    if (node.type === 'AssignmentExpression' && node.left.type === 'MemberExpression' && !node.left.computed) {
      const event = node.left.property.name.replace(/^on/, '');
      if (node.left.property.name.startsWith('on') && CONTINUOUS_EVENTS.includes(event)) continuous.push([event, handlerOf(node.right)]);
    }
  });
  for (const [event, fn] of continuous) {
    if (!fn?.body) continue;
    walk(fn.body, (node) => {
      if (isStateWrite(node)) {
        report(node.callee.property, 'warning', `state ${node.callee.property.name} in a "${event}" handler commits a revision and an undo step per event; use app.state.gesture() and commit when the drag ends`);
      }
    });
  }

  walk(ast, (node) => {
    if (node.type !== 'CallExpression' || node.callee.type !== 'MemberExpression' || node.callee.computed) return;
    const method = node.callee.property.name;
    const target = node.callee.object;
    const [first] = node.arguments;
    if (isApp(target)) {
      if (method === 'ready' || method === 'reportReadyWhenSettled') signalsReady = true;
      else if (method === 'view') checkViewId(first);
      else if (method === 'query') checkQueryId(first);
      else if (method === 'datasource') checkDatasourceId(first);
    } else if (method === 'render' && handleId(target, 'view')) {
      checkRender(handleId(target, 'view'), first);
    } else if ((method === 'run' || method === 'explain') && handleId(target, 'query')) {
      checkValues(property(first, 'overrides'));
    } else if (isState(target)) {
      if (method === 'set') checkValues(first);
      else if (method === 'key') {
        const name = literal(first);
        if (typeof name === 'string') checkKey(first, name);
      } else if (method === 'unset') {
        const names = literal(first);
        for (const name of Array.isArray(names) ? names : [names]) if (typeof name === 'string') checkKey(first, name);
      }
    } else if (method === 'set' && handleId(target, 'key')) {
      const name = literal(handleId(target, 'key'));
      if (typeof name === 'string' && state[name]) checkValue(first, name);
    } else if (method === 'subscribeDomain' && handleId(target, 'key')) {
      const name = literal(handleId(target, 'key'));
      const decl = typeof name === 'string' ? state[name] : undefined;
      const domain = decl?.domain;
      if (decl && ((!domain?.members && !domain?.fromQuery) || !['single', 'list'].includes(decl.cardinality ?? 'single'))) {
        report(node.callee.property, 'error', `state key "${name}" has no members or fromQuery domain on a single or list key, so subscribeDomain throws UNSUPPORTED`);
      }
    }
  });
}

const CONTINUOUS_EVENTS = ['input', 'pointermove', 'mousemove', 'touchmove', 'drag', 'brush'];

const files = sourceFiles(join(content, 'src'));
for (const path of files) {
  if (!path.endsWith('.min.js')) {
    checkFile(path);
    continue;
  }
  const where = relative(workspace, path);
  findings.push({ where: `${where}:1:1`, file: where, line: 0, level: 'warning', message: 'looks like a third-party library; move it to content/libs/ (not checked)' });
}
const twb = twbDatasources(workspace);
if (twb) {
  const manifestFile = relative(workspace, join(content, 'app-manifest.json'));
  for (const d of manifest.datasources ?? []) {
    if (typeof d.datasourceId !== 'string' || twb.names.has(d.datasourceId)) continue;
    const byCaption = [...twb.names].find(([, caption]) => caption === d.datasourceId)?.[0];
    const hint = byCaption
      ? `; that is its caption, use its name "${byCaption}" (named queries send datasourceId to the server, which does not match captions)`
      : ` (names in ${twb.file}: ${list(twb.names.keys())})`;
    findings.push({
      where: `${manifestFile}:1:1`,
      file: manifestFile,
      line: 0,
      level: 'error',
      message: `datasource "${d.id}": datasourceId "${d.datasourceId}" is not a datasource name in ${twb.file}${hint}`,
    });
  }
}
if (createdIn && !signalsReady) {
  findings.push({
    where: `${relative(workspace, createdIn)}:1:1`,
    file: relative(workspace, createdIn),
    line: 0,
    level: 'error',
    message: 'the app never signals ready: call app.reportReadyWhenSettled() after setting up its views, or app.ready() once the screen is current',
  });
}
findings.sort((a, b) => a.file.localeCompare(b.file) || a.line - b.line);
for (const f of findings) process.stdout.write(`${f.where} ${f.level} ${f.message}\n`);
const errors = findings.filter((f) => f.level === 'error').length;
if (!findings.length) process.stdout.write('ok: the app code matches app-manifest.json\n');
process.exit(errors ? 1 : 0);
