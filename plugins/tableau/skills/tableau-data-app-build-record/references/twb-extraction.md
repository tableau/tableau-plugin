# Workbook XML Extraction

Read this when running or interpreting `extract_twb_metadata.py`, or when Python is unavailable and the XML must be read by hand.

***

## Running the extractor

```
python3 -I "[skill folder]/scripts/extract_twb_metadata.py" twb "[path]" --out "[scratch]/xml-metadata.json"
```

- `[path]` is a `.twbx`, a `.twb`, or an unpacked workspace folder (the folder that holds `[App Name].twb` and `Packages/`).
- A `.twbx` is read in memory; the script never extracts it. Unpack it separately only when the record must be embedded (see SKILL.md, Record mode, step 5): unzip into a new empty folder, never run anything from it.
- Use `-I` so Python ignores the current directory and environment.
- Standard library only. On Windows the interpreter may be `python` or `py -3`; use whichever runs. If none runs, fall back to the manual reading below and set `xml.extraction` to `manual`.

A data app builds its own query in `Packages/[id]/content/src/app.js`, so the worksheet usually declares few or no fields. The extractor therefore also reads the query fields from the scripts under `content/` (skipping minified files and `tableau.extensions.*` files, and ignoring comments, so the scaffold's example query does not count). It follows three patterns: a literal (`fieldCaption: 'Sales'`), a constant map of string literals (`var F = {sales: 'Sales'}` then `fieldCaption: F.sales` or `F['sales']`), and a helper function whose parameter is the caption (`function dim(c) { return {fieldCaption: c}; }` called as `dim('Sales')` or `dim(F.sales)`). Each caption is attributed to every datasource that holds a field of that name or caption (a name held by two datasources is listed under both). Anything else (templates, variables, computed names) is counted in `unresolvedFieldCaptions`; when it is not empty, say in Known gaps that queried fields may be under-reported.

The data app wiring script writes fields as `metadata-record` elements (with `local-name`, `local-type` and a numeric `role` attribute: 0 dimension, 1 measure) instead of `column` elements. The extractor reads both and labels the source of each field (`datasource`, `worksheet-dependency` or `metadata-record`).

***

## What the output contains

| Key | Meaning |
|---|---|
| `twbFile`, `twbSha256`, `factsSha256`, `appSha256` | The workbook XML read and its byte hash; a hash of the facts only (datasources, field names, captions, types and roles, calculations, parameters, origins, and the field names the app queries); and a hash of every non-vendored file under `Packages/`. A re-saved but unchanged workbook changes only `twbSha256`. A changed filter or chart changes only `appSha256`. The facts hash does not see filters, aggregations or chart code |
| `datasources[]` | One entry per datasource except `Parameters`: `caption`, `kind`, `repositoryId`, `site`, `dataFiles`, `fields[]`, `calculations[]`, `credentialAttributesPresent`, and three field lists: `dependencyFields` (declared on the worksheet), `queriedFields` (named by `fieldCaption` in the app's `content/` scripts that this datasource holds), and `usedFields` (their union) |
| `unattributedQueryFields[]` | Field captions the app's scripts query that no wired datasource holds |
| `adHocCalculations[]` | Each ad hoc query calculation in the app's scripts: `file`, `alias` and `formula` (the `calculation` string, followed through constant maps and helper-function arguments; `null` when it is built from variables, which also counts in `unresolvedFieldCaptions`) |
| `unwiredColumns[]` | For each CSV under `Data/`: the header's column count, how many columns ship unwired, and personal-data hints among them. Other file types are listed with "header not read" |
| `adHocCalculationAliases[]` | `fieldCaption` labels on query objects that also carry a `calculation` key (ad hoc calculations; not field names) |
| `unresolvedFieldCaptions[]` | Per script, how many `fieldCaption` values could not be followed (templates, variables, computed names) |
| `personalDataFieldHints` (per datasource) | Fields whose name suggests personal data (name, email, phone, address, profile, birth, gender, age, and similar); a hint to check, not a finding |
| `inlineDataHints[]` | Scripts with an array of 20 or more objects or 50 or more short values (heuristic hint of hardcoded data; counts only) |
| `parameters[]` | Workbook parameters with datatype, domain type and `allowedValueCount` (never the values or the current value) |
| `worksheets[]`, `dashboards[]` | Names only |
| `packages[]` | Per data app package: `packageDir`, `id`, `name`, `version`, `requestedOrigins`, `requestedOriginsShape`, `trexFiles`, and `manifestError` when the manifest cannot be read |
| `secretScan` | Count of secret-like patterns per file under `Packages/`; never contains values. Each finding has a `kind`: `secret`, or `personal` (an email or local user path). `skipped` lists files over 2 MB that were not scanned (name and size); `notScanned` lists vendored or minified files that were left out on purpose |
| `embeddedRecord` | The record inside the workbook. `layout` is `resources` (`Resources/build-metadata.json` plus the blocks in `SPEC.md`, `DESIGN.md`, `DATA-CONTRACT.md` and `CHANGELOG.md`), `legacy` (`Resources/.agents/build-record/`, apps built before Claude 1.8.0 or Codex 1.2.0) or null. `buildMetadata` is the parsed JSON; `buildMd` is the cleaned record document (the four blocks joined, or the legacy `BUILD.md`, up to 200 KB each); `buildMdMissing` lists docs with no block. `agentDocs` lists the other Markdown files under `Resources/`. `businessPreferences` gives `present` and the number of `# ` rules in `Resources/Agent/BusinessPreferences.md` (never the rules) |
| `dataFiles` | Files under `Data/` |

`kind` values: `published` (a `sqlproxy` connection), `embedded-file` (a connection with a file name, reduced to a `Data/` path or file name), `embedded` (another connection class), `unknown` (no connection found).

Not recorded, by design: data source server host names (`serverHostRecorded` is always false), credential values (only attribute names appear in `credentialAttributesPresent`), and absolute local paths. Strings read from the workbook are passed through the redactor before they are output.

Exit codes: 0 success; 2 for a missing path, a file that is not a zip, unreadable XML, or an oversized input (a one-line `error:` message, no traceback); `check` returns 1 when it finds a pattern.

***

## Manual reading (fallback)

Read the `.twb` with the Read tool in sections. Use only these locations:

1. `workbook/datasources/datasource`: skip the one named `Parameters`.
   - `@caption`, `@name`
   - `connection/@class`: `sqlproxy` means published; `repository-location/@id` (or the `sqlproxy` connection's `@dbname`) is the repository ID
   - `connection` or `named-connection` with `@filename` (and optional `@directory`): embedded file; keep only the part starting at `Data/`, never an absolute path
2. `datasource/column`: `@name` (strip the brackets), `@caption`, `@datatype`, `@role`, `@type`. A child `calculation/@formula` makes it a calculation; a `calculation` with no formula (a bin or group) stays an ordinary field. Also read `connection/metadata-records/metadata-record[@class='column']`: `local-name`, `local-type`, and the `role` attribute (0 dimension, 1 measure).
3. The datasource named `Parameters`: each `column` is a parameter; read `@param-domain-type` and count its `member` elements. Never record `@value` or the members.
4. `worksheet//datasource-dependencies[@datasource=...]`: `column` and `column-instance/@column` show which fields the sheet declares. Then read `Packages/[id]/content/src/app.js` and list each `fieldCaption: "[name]"` in its queries; attribute each to the datasource that holds that field.
5. `Packages/[id]/manifest.json`: `requestedOrigins` must be one space-separated string. An array or a differently named key is ignored by Tableau; report it as a gap.

If a location is absent, write "not found in the workbook XML" and leave the fact out. Do not fill it from memory.

***

## Interpreting the result

- **"Used" means wired or queried.** For a datasource wired by the wiring script, `usedFields` includes every field the script wrote to the sheet, whether or not the app's query names it. Say "wired or queried" when you describe these fields, not "used by the app". For a non-primary datasource the wiring script writes no sheet dependencies, so its used fields come only from the app's queries; its roles come from the `metadata-record` role attribute. Neither is drift.
- **Empty `datasources[]`:** the scaffold ships an empty `<datasources/>`; the datasource was never wired. Record this as an open item.
- **`kind: embedded`:** `get-datasource-metadata` needs the workbook LUID, and the site must allow embedded querying. Check `queryability` from `get-workbook`.
- **Calculation formulas:** copy as read. They may reference fields not in `usedFields`; that is normal.
- **Duplicate captions:** two fields can share a caption. Inside the workbook, `name` is the identity. When matching against `get-datasource-metadata`, use the `fieldName` it returns (it normally equals the XML `name`).
- **`credentialAttributesPresent` not empty:** a connection holds saved credential attributes. Say so in the Governance section (attribute names only) and advise the user to review how the workbook is shared.
- **`secretScan.findings` not empty:** follow redaction rule 4 in `build-record-format.md`.
- **`requestedOriginsShape` not `str`:** the origins are not valid for Tableau. Record the shape and tell the user; `tableau-data-app-authoring` fixes it with its origins script.
