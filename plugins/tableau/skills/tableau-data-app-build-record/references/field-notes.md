# Field Notes

Platform behaviors observed in three field tests (2026-12-10 and 2026-12-11), and the limits that are still open. Read this when a tool result looks surprising. The rules in SKILL.md and the other reference files already account for everything below; this file explains why.

***

## Test history

| Round | Setup | Result |
|---|---|---|
| 1 | Four public community workbooks rebuilt as data apps from embedded CSV data and published to Personal Space. Two built with Record mode on; two retrieved by fresh agents from Tableau Cloud with no record | Records matched the workspaces; retrieve agents reconstructed the wired fields exactly; the embedded record survived a publish and download unchanged |
| 1, re-test | One new Record build and one Retrieve after the round-1 fixes | Confirmed the fixes (comment stripping, constant-map fields, embedded grounding, autonomous iterations) |
| 2 | Four multi-datasource workbooks on a large corporate site, rebuilt live against their published datasources (2 to 4 each, two with row-level security), with downloads mostly blocked and a content-tag allow-list on the MCP server | All four built, published and recorded; validation passed on every write; no names, emails or data values reached any record |
| 3 | The 1.7.0 scripts on two of the round-2 apps, read-only: a Retrieve from a packaged app (4 published datasources) and a Record update of a workspace (2 published datasources, one multi-table), both with records written by an earlier version; live grounding against Tableau Cloud | Both records adopted, upgraded to schema 1.3 and validated (A: 6 of 6 applicable checks, check 7 skipped with one copy; B: 7 of 7); drift 0 removed, 0 changed; five script fixes came out of it (below) |

Grades: 82.0 (self-graded first version), 89.0 (independent, before round 2), 93.3 (independent, 1.5.0, with round-1 and round-2 evidence), 90.9 then 94.7 (independent, 1.7.0, with all three rounds and the test suite, before and after the grader's fixes).

Layout change (Claude 1.8.0, Codex 1.2.0, 2026-12-15): the record moved into the app's `Resources/` docs to match the authoring skill's new layout. A round-2 workspace with an older record was moved and validated 7 of 7. Round 4 (same day) published a moved round-1 app to Personal Space and downloaded it: every `Resources/` file, `Agent/BusinessPreferences.md` included, came back byte-identical, and the embedded datasource checked clean with `workbookLuid`. A minimal synthetic `.twb` was refused by Tableau (missing published datasource, then a server error), so the synthetic fixture is for local tests only.

Round 3 found and fixed: an older record's narrative lives only in its `BUILD.md`, so `frame` takes `--build-md`; a record adopted from another session did not bump its version on the next change; a metadata result that covers only some used fields was counted as a full check (now `unverified`, "partial check"); a query-time formula joined with a function call was recorded as its first piece (now "built from variables"); one open item per undetermined calculation (31 on one app) became one item.

***

## Verified Tableau Cloud behaviors

**Publishing and packaging**
- `Resources/.agents/` survived publish and download; the embedded record came back byte-identical (2 of 2 apps, tested before the record moved to `Resources/`). The current authoring packager packs all of `Resources/` but skips hidden files and folders, so `Resources/.agents/` no longer ships; the record now lives in visible `Resources/` docs.
- Tableau Agent reads business preferences only from `Resources/Agent/BusinessPreferences.md` (singular `Agent`), one `# ` heading per rule after front matter, and drops rules past its count and size limits.
- Publishing rewrites the `.twb`: `twbSha256` changes while `factsSha256` and `appSha256` stay the same. This is why staleness uses three hashes.
- `publish-workbook` can time out. With `overwrite: false` a single retry is safe: a second publish under the same name fails on the collision instead of duplicating.
- The record copy inside a packaged `.twbx` always lags the workspace copy by the package and publish iterations.

**`get-workbook`**
- A connection to a published datasource is listed as `datasourceType: embedded` with a `publishedParent`. Only entries without a `publishedParent` are truly embedded.
- The embedded copy's name can differ from the published name.
- On a site with a content-tag allow-list, `get-workbook` refuses the user's own newly published app until it is tagged, and so does `download-workbook` (seen again a day later). Retrieve then works from the local `.twbx` or the standalone record.

**`get-datasource-metadata`**
- `mcp.resultInfo` carries `totalFields`, `matchedFields` and `unknownFieldNames`.
- `name` is the caption; `fieldName` is the internal name and often differs.
- Types and roles come back upper case (`REAL`, `MEASURE`); the XML uses lower case.
- Embedded datasources report no `role`.
- With an embedded copy's LUID and `workbookLuid`, it returns the workbook's own calculations and parameters. It sometimes returns 400 or 503 for these calls even when `queryability.isQueryable` is true.
- Parameter member lists and current values come back even when `fieldNames` is set, and they can hold people's names.
- Fetching every field of a very wide datasource (hundreds of fields) can overflow the tool output; ask for named fields instead, 50 per call, and pass every batch to `ground`.
- A published datasource's own calculations come back with `columnClass: CALCULATION`; the workbook wires them as ordinary fields, which is not drift.

**`download-workbook`**
- Returns a `resource_link` whose `uri` expires in about 60 seconds; `size` is null and `name` is URL-encoded.
- On some sites it is refused (403) for most workbooks even when the user can view them. The metadata fallback covers this case.

**Discovery**
- `list-workbooks` returns no modified time; `search-content` returns `modifiedTime` and, for some rows, `upstreamDatasources` (LUID and name).
- Filter values cannot contain `&` or `,`; `name:in:[a,b]` and wildcards (`name:eq:*word*`) work; square brackets in a name break `name:eq:`, so use a wildcard.
- A content-tag allow-list makes `list-datasources` say results were "filtered out by the server configuration" and `get-datasource-metadata` say the datasource "does not have one of the allowed tags". This is not a permission failure.

**Row-level security**
- A builder without entitlement sees no rows, and `query-datasource` rejects filter values it cannot see. Treat empty results as a Known gap, not drift.

**Rendering**
- `get-view-image` returns a sign-in page or only a title for data app views, so it cannot confirm that an app renders. Someone has to open the app in a browser.

***

## Data app authoring behaviors that affect the record

- The wiring script stores captions as field names, and only the primary datasource gets sheet dependencies. Non-primary datasources show used fields only once `app.js` queries them.
- The scaffold's starter `app.js` contains an example query in a comment; the extractor ignores comments for that reason.
- The CSV connection the wiring script writes declares no character set, so accented names in a data file may display wrongly.
- The extension's `.trex` description says "published datasource" even for an embedded file, and carries the template's author email by design.
- Vega-Lite is the default chart library but is not shipped. CDNs may be blocked in the build sandbox while the npm registry is reachable. Vega-Lite 6 needs `structuredClone`, which some test environments lack.

***

## Open limits

- Tableau Server has not been field-tested; the grounding reference has a fallback.
- Real ChatGPT exports have not been tested; parsing is best effort (a synthetic export is in the test suite).
- Governed rules: `query-knowledge-context` ran once (round 1 re-test) and returned no match; no site with governed rules has been tested, so its call shape is unverified.
- Redaction is pattern matching plus a check gate. It misses secrets written in plain prose; read the output before sharing it.
- No tool can confirm how an app renders; the record covers structure, not appearance.
