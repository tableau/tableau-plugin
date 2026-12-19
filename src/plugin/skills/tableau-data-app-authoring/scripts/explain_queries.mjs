#!/usr/bin/env node
// Checks a data app's content/app-manifest.json with the vendored library and prints each named query
// expanded to plain HBI, so it can be previewed with query-datasource before publishing.
//
// Usage: node explain_queries.mjs <workspace dir> [--state '<json>'] [--query <id>]...
//   --state   state values to expand against (defaults apply to the rest)
//   --query   only these query ids (default: every query)
// Exit 0 when every query expands; 1 with the library's error code and message otherwise.

import { describe, die, loadWorkspace } from './workspace.mjs';

const args = process.argv.slice(2);
const workspace = args.shift();
if (!workspace) die('usage: explain_queries.mjs <workspace dir> [--state <json>] [--query <id>]...');
let state = {};
const only = [];
while (args.length) {
  const flag = args.shift();
  const value = args.shift();
  if (value === undefined) die(`${flag} needs a value`);
  if (flag === '--state') {
    try {
      state = JSON.parse(value);
    } catch (e) {
      die(`--state is not JSON: ${e.message}`);
    }
  } else if (flag === '--query') only.push(value);
  else die(`unknown flag ${flag}`);
}

const { manifest, lib, dialect } = await loadWorkspace(workspace);

const results = {};
let failed = false;
try {
  lib.checkManifest(manifest, dialect);
  const declared = new Set((manifest.queries ?? []).map((q) => q.id));
  const unknown = only.filter((id) => !declared.has(id));
  if (unknown.length) die(`--query ${unknown.join(', ')} isn't declared in app-manifest.json (declared: ${[...declared].join(', ') || 'none'})`);
  for (const query of manifest.queries ?? []) {
    if (only.length && !only.includes(query.id)) continue;
    try {
      const plan = lib.explain(manifest, dialect, query.id, state);
      const datasource = (manifest.datasources ?? []).find((d) => d.id === query.datasource);
      results[query.id] = { datasourceId: datasource?.datasourceId, ...plan };
    } catch (e) {
      failed = true;
      results[query.id] = { error: describe(e) };
    }
  }
} catch (e) {
  die(describe(e));
}
process.stdout.write(JSON.stringify(results, null, 2) + '\n');
process.exit(failed ? 1 : 0);
