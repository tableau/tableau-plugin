// Shared by explain_queries.mjs and check_app.mjs: finds a data app's content/ and loads the library from content/libs/.

import { copyFileSync, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

export function die(message) {
  process.stderr.write(`error: ${message}\n`);
  process.exit(1);
}

export function describe(error) {
  const detail = ['key', 'queryId', 'path', 'reason'].filter((k) => error[k] !== undefined).map((k) => `${k}=${error[k]}`);
  const head = error.code && !String(error.message).startsWith(error.code) ? `${error.code}: ${error.message}` : String(error.message);
  return `${head}${detail.length ? ` (${detail.join(', ')})` : ''}`;
}

export async function loadWorkspace(workspace) {
  const packages = join(workspace, 'Packages');
  if (!existsSync(packages)) die(`no Packages/ under ${workspace}`);
  const ids = readdirSync(packages).filter((d) => existsSync(join(packages, d, 'content', 'src')));
  if (ids.length !== 1) die(`expected one package under ${packages}, found ${ids.length}`);
  const content = join(packages, ids[0], 'content');

  // The vendored files are ES modules with no package.json, so load copies from a "type": "module" dir.
  const modules = mkdtempSync(join(tmpdir(), 'data-app-'));
  process.on('exit', () => rmSync(modules, { recursive: true, force: true }));
  writeFileSync(join(modules, 'package.json'), '{"type":"module"}');
  for (const file of ['data-app.js', 'data-app-tableau.js']) {
    const path = join(content, 'libs', file);
    if (!existsSync(path)) die(`missing ${path}`);
    copyFileSync(path, join(modules, file));
  }
  let lib;
  let tableau;
  try {
    lib = await import(pathToFileURL(join(modules, 'data-app.js')).href);
    tableau = await import(pathToFileURL(join(modules, 'data-app-tableau.js')).href);
  } catch (e) {
    die(`the data app library does not load: ${e.message}`);
  }

  const manifestPath = join(content, 'app-manifest.json');
  if (!existsSync(manifestPath)) die(`missing ${manifestPath}`);
  let manifest;
  try {
    manifest = JSON.parse(readFileSync(manifestPath, 'utf8'));
  } catch (e) {
    die(`app-manifest.json is not valid JSON: ${e.message}`);
  }
  return { content, manifest, lib, dialect: tableau.hbiDialect };
}
