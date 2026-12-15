# Build Record Format

Read this before writing or updating any record file. The record is kept in the data app's own docs, in the workspace's `Resources/` folder (packed into the `.twbx` by `tableau-data-app-authoring`), plus one data file:

| File | The record's part | Sections |
|---|---|---|
| `Resources/SPEC.md` | Spec | the record header, then Resume here |
| `Resources/DESIGN.md` | Design | Handoff for the next developer (layout, setup, dependencies, decisions, gotchas, query-time calculations) |
| `Resources/DATA-CONTRACT.md` | Data contract | Governance and review, then Provenance and gaps |
| `Resources/CHANGELOG.md` | Changelog | Direction log |
| `Resources/build-metadata.json` | The same facts as structured data, for tools and for the next session | the schema below |

Each part sits in its doc between `<!-- build-record:start ... -->` and `<!-- build-record:end -->`. Everything outside the markers belongs to `tableau-data-app-authoring` and is never changed. A doc that does not exist yet is created with a one-line title (`# Spec`, `# Design`, `# Data contract`, `# Changelog`) and the block. The standalone copy in the user's output folder is `[App Name] - Build Record.md` (the title line, then the four parts in the order above) and `[App Name] - build-metadata.json`.

Apps built before Claude 1.8.0 or Codex 1.2.0 kept the record as `BUILD.md` and `build-metadata.json` in `Resources/.agents/build-record/`. That folder is hidden and no longer packed; it is read for retrieve, and the record moves to `Resources/` at the app's next update.

`Resources/Agent/BusinessPreferences.md` is Tableau Agent's business-rule file (one `# ` heading per rule, after YAML front matter). The record counts its rules in the data contract and adds a rule only when the user states it and says yes; it never renames, reorders or rewrites that file.

***

## Provenance tags

Every fact in both files carries exactly one tag. The tag is how a reader knows how far to trust it.

| Tag | Meaning | Allowed source |
|---|---|---|
| `confirmed-file` | Read from a file in the workbook package (the .twb, `manifest.json`, a .trex, or `content/src/app.js`) by `extract_twb_metadata.py`, or by hand (recorded as `extraction: manual`), in this session | The file itself |
| `confirmed-tool` | Returned by a Tableau MCP tool in this session; the entry names the tool and the as-of date | `get-datasource-metadata`, `get-workbook`, `list-datasources`, `list-workbooks`, `search-content`, `download-workbook`, `query-datasource` (when the builder ran it to check a query), `get-view-image` (the render-check outcome only), or a `publish-workbook` result shown in this conversation (workbook LUID and URL only) |
| `from-transcript` | Stated by the user, or visible in the current chat (Codex, Claude or ChatGPT) or a pasted or uploaded Claude or ChatGPT export; cite the message number for an export | Conversation text |
| `from-docs` | Copied from the authoring text in `Resources/SPEC.md`, `DESIGN.md`, `DATA-CONTRACT.md` or `CHANGELOG.md` (outside the markers), `Resources/Agent/BusinessPreferences.md`, or an older app's `Resources/.agents/` docs; name the file | Existing app docs |
| `inferred` | The agent's own conclusion; say what it rests on | Anything else |

Rules:
1. Datasource, field, calculation, parameter and origin facts may only be `confirmed-file`, `confirmed-tool` or `from-docs`. If none applies, leave the fact out and list the gap under Open items.
2. Intent, audience and the reason behind a decision may be `from-transcript`, `from-docs` or `inferred`. Never upgrade `inferred` to a confirmed tag.
3. A `confirmed-file` field that the live datasource no longer returns keeps its tag and also gets a drift entry (see Drift below).
4. In a datasource table the row's tag is `confirmed-file` (the facts come from the files); the Verified column holds `confirmed-tool` or `unverified`.
5. Do not tag as `from-docs` text you wrote in this same session; tag it by its real source.
6. Open items produced by the extractor are tagged `confirmed-file`; other open items `inferred` or `from-transcript`.

***

## Redaction rules (apply before writing)

Never write these to either file or show them in chat: passwords, API keys, tokens, JWTs, private keys, connection strings (including their database host names), credentials inside URLs, data source server host names, absolute local paths with a user name, email addresses, and row-level data values. The extractor never records a data source host from the XML, and the redactor removes connection-string URLs from text. Recorded on purpose because governance needs them: the Tableau site name, the published workbook URL, and the origins in `requestedOrigins`. Anyone who can download the workbook can read the `Resources/` copy. Redaction is pattern matching, not a guarantee: it misses secrets written in plain prose, so read the output before sharing it.

1. Run `python3 -I [skill folder]/scripts/extract_twb_metadata.py redact [file]` on any text taken from a chat or export before distilling it, and use the cleaned text.
2. Describe a credential by its role only ("a Spotify client secret was needed; user supplied it outside the package"). Never include a value, even partly.
3. Run `python3 -I [skill folder]/scripts/extract_twb_metadata.py check "[App Name] - Build Record.md" "[App Name] - build-metadata.json"` as the last step. Exit code 1 means a pattern matched: redact it and re-run. Do not hand over files that fail.
4. If `secretScan.findings` in the extractor output is not empty, tell the user which file in `Packages/` holds a secret (file name and category only), advise removing it from the package and rotating it, and do not copy it anywhere.
5. Record the redaction counts from the `redact` step in `redactions` in the JSON.
6. Formulas and field names are copied exactly, with one exception: if `check` flags text inside a formula, replace only the matched substring with the placeholder and add the formula's name to `redactions` as `formula-edited`.

***

## The parts, as the standalone document shows them

`record_tool.py render` writes these; the skeleton is for reading them, and for writing by hand when Python is unavailable. In the workspace, each part goes in its own doc (the table above). Keep the headings exactly as shown so retrieve mode can find them.

```
# [App Name] - Build Record

Record version: [n] | Last updated: [YYYY-MM-DD] | Source of direction: [Claude chat | agent chat | pasted export (Claude) | pasted export (ChatGPT) | existing agent docs | mixed | none]
Workbook: [local .twbx file name, no folder path | published (workbook LUID is in build-metadata.json) | published and local | built in this chat]
Workbook XML hash (sha256, first 12): [hash] | Facts hash (first 12): [hash] | App hash (first 12): [hash] | Datasource checks: [date, or "not run"]
Machine-readable copy: Resources/build-metadata.json

## Resume here
Intent: [one sentence, tag]
Audience and role: [strategic | operational | analytical | hybrid]: [one line, tag]
Current state: [fill this template, then at most 2 free lines: "[n] datasources ([kinds]); [m] fields used; [k] calculations; [p] parameters; last change: it-[id] ([triggers]) on [date]; datasource check: [date or not run]"]
Next steps: [numbered, max 5]
Open items: [numbered; each says what is missing and who can supply it]

## Handoff for the next developer
Workspace layout: [folders and the one file that matters: Packages/[id]/content/src/app.js]
Setup: [what the next person needs: Tableau access, project, datasource permissions]
Dependencies: [files under Packages/[id]/content/ other than app.js, index.html and styles.css (vendored libraries) by file name, with a version only if the file's header, a `LICENSES.txt` or a `package.json` in the package states one; external origins; published datasources]
Decisions that are not obvious: [bullets, each with its reason and tag]
Gotchas: [bullets]
### Query-time calculations in the app
| Datasource | Name | Formula as written in app.js | Tag |
|---|---|---|---|
Rebuild or republish: use `tableau-data-app-authoring` (package with its packager, then publish with an explicit yes)

## Governance and review
### Datasources
| Caption | Kind | Repository ID or data file | Verified | Tag |
|---|---|---|---|---|
### Fields wired or queried by the app
| Datasource | Field | Type | Role | Tag |
|---|---|---|---|---|
### Calculations
| Datasource | Name | Formula | Tag |
|---|---|---|---|
### Parameters
| Name | Type | Allowed values (count) | Tag |
|---|---|---|---|
### External origins and hardcoded data
[origins from requestedOrigins, or "none declared"; files under Data/; `inlineDataHints` (heuristic: an array of 20 or more objects or 50 or more short values in a script), or "none detected (heuristic)"]
### Secrets and credentials
[Secret scan: files scanned, findings by file and category (kind `secret` or `personal`; the author email in a .trex is expected and not reported), or "no findings". Credential attributes saved in connections: attribute names per datasource, or "none". Fields queried but not in any wired datasource: names, or "none". Files not scanned: the count of `secretScan.notScanned` (vendored or minified). Possible personal-data fields, by name (`personalDataFieldHints`, plus `unwiredColumns` personal-data hints for columns that ship unwired in a data file): names, or "none detected"; if any, add that the packaged data file is readable by anyone who can download the workbook]
### Business preferences
[The number of rules in Resources/Agent/BusinessPreferences.md that Tableau Agent reads, "no Resources/Agent/BusinessPreferences.md in the workbook", or "not read". Never copy the rules here]
### Access
[Project name and the `queryability` result per upstream datasource from `get-workbook`; "not readable through the Tableau MCP (content tag restriction)" when the server refuses for tags; or "not published". If an access summary was shown at publish, write only "access summary shown at publish, not recorded"; never write grantee or viewer names or claims. Otherwise "permissions not retrieved"]

## Provenance and gaps
Counts by tag: [confirmed-file n | confirmed-tool n | from-transcript n | from-docs n | inferred n] (count once each: every iteration (the Direction log rows), every decision bullet in the Handoff, every table row in the Handoff and Governance sections, and every open item)
Redactions: [counts by category]
Known gaps: [what could not be verified and why, including files the scan skipped and "extract not included" when the workbook has an extract. Add "no rows visible to the builder (row-level security)" when that happened. Always include: "this record is as of its last update and does not contain the details of any later publish", and, when app.js builds field names from variables, "queried fields may be under-reported"]

## Direction log
Latest 10 iterations in full, older ones as one line each.
| ID | Date | What the user asked for ("(build step)" when direction is null) | What changed | Why | Tag |
|---|---|---|---|---|---|
```

Section rules:
- Resume here is at most 25 lines. If it is longer, the script moves the overflow of open items to build-metadata.json and says so.
- Field and calculation tables in Governance and review list only fields in `usedFields` (the union of fields the worksheet declares and fields the app's `app.js` query names, see `twb-extraction.md`), plus every calculation. If a datasource has more than 50 used fields, list the first 50 by name order and state the total.
- Fields in `unattributedQueryFields` (named in a query but found in no wired datasource) go to Open items with the text "queried but not in any wired datasource: [names]". They usually mean a datasource was never wired or a field was renamed.
- Formulas are copied exactly, after redaction. Never reformat or "fix" a formula.
- Dates are ISO (`YYYY-MM-DD`). If the date of an iteration is unknown, write `unknown` in the record document and `null` in the JSON; do not guess.
- Escape `|` as `\|` inside Markdown table cells; keep values raw in the JSON.
- The "Query-time calculations in the app" table has one row per `appCalculations` entry; write "none" when there are none.
- Ordering: tables sorted by datasource caption, then field name; iterations by id; at most 5 next steps in Resume here.
- With more than 10 datasources, give one summary table of all datasources, fields tables (with their calculations) for the 10 with the most used fields, ties broken by caption, and say how many were omitted.
- If `secretScan.skipped` is not empty, name each skipped file and its size under Known gaps and do not write "no findings" in the secret scan line. If a skipped file is a script under `content/`, also say that queried fields may be under-reported.

***

## build-metadata.json schema (version 1.3)

```
{
  "schemaVersion": "1.3",
  "recordVersion": 1,
  "generatedAt": "[ISO timestamp]",
  "generatedBy": "tableau-data-app-build-record",
  "app": {
    "name": "[App Name]",
    "packageId": "[com.tableau.mcp.slug or null]",
    "workbookLuid": "[luid or null]",
    "publishedUrl": "[the view `url` from the publish result or get-workbook, or null]",
    "role": "strategic | operational | analytical | hybrid | unknown",
    "audience": "[text or null]",
    "audienceTag": "from-transcript | from-docs | inferred"
  },
  "sources": [
    {"platform": "claude | chatgpt | unknown", "kind": "live-chat | pasted-export | uploaded-export | existing-docs", "capturedAt": "[date]", "messageCount": 0}
  ],
  "xml": {"twbFile": "", "twbSha256": "", "factsSha256": "", "appSha256": "", "extractedAt": "", "extraction": "script | manual"},
  "datasources": [
    {
      "caption": "", "kind": "published | embedded-file | embedded | unknown",
      "repositoryId": null, "site": null, "luid": null, "dataFiles": [],
      "verification": "confirmed-tool | unverified | not-yet-published", "verifiedAt": null,
      "usedFields": [], "fieldCount": 0, "liveFieldCount": null, "personalDataFieldHints": [],
      "drift": {"checkedAt": null, "removed": [], "changed": [], "liveFieldCountBefore": null},
      "credentialAttributesPresent": [],
      "fields": [{"name": "", "caption": "", "datatype": "", "role": "", "logicalTable": null, "tag": "confirmed-file"}],
      "calculations": [{"name": "", "caption": "", "formula": "", "tag": "confirmed-file"}]
    }
  ],
  "unattributedQueryFields": [],
  "inlineDataHints": [],
  "secretScan": {"filesScanned": 0, "findings": [], "skipped": [{"file": "", "bytes": 0}], "notScanned": [{"file": "", "reason": ""}]},
  "unresolvedFieldCaptions": [{"file": "", "count": 0}],
  "parameters": [{"name": "", "caption": "", "datatype": "", "allowedValueCount": null, "tag": "confirmed-file"}],
  "appCalculations": [{"datasource": "", "name": "", "formula": "", "tag": "confirmed-file"}],
  "origins": {"requested": [], "tag": "confirmed-file"},
  "iterations": [
    {
      "id": "it-001", "date": "YYYY-MM-DD or null", "triggers": ["datasource | query | chart | origin | package | publish | requirement"],
      "actor": "user | assistant",
      "direction": "[the user's message after redaction, first 40 words; null for a build step with no new user message]",
      "changes": ["[what changed]"],
      "decisions": [{"text": "", "why": "", "tag": "from-transcript"}],
      "tag": "from-transcript"
    }
  ],
  "openItems": [{"text": "", "owner": "[a role such as 'app builder' or 'datasource owner', never a person's name]", "tag": "inferred"}],
  "redactions": {}
}
```

Rules:
- Copy only the schema keys from the extractor output (it emits more, such as `internalName`, `connectionClasses`, `dependencyFields`, `queriedFields`, `source`, `hidden` and `requestedOriginsShape`; leave those out). In each datasource, `fields` holds the extractor's `fields[]` records whose caption (or name, when there is no caption) appears in `usedFields`, with no 50-field cap; `calculations` holds every record from the extractor's `calculations[]` (a queried calculation also appears in `usedFields` but is stored only here); `fieldCount` is the number of fields wired in the workbook XML (from the extractor); `liveFieldCount` is the tool's `mcp.resultInfo.totalFields` at the last check. `drift` sits inside each datasource. `appCalculations` lists the calculations the app builds at query time: one row per `adHocCalculations` alias from the extractor, formula copied exactly after redaction, `datasource` set to the caption the query reads (or the only datasource), otherwise `null` plus an open item. `logicalTable` is set only for multi-table datasources where a caption appears in more than one logical table. Parameters never carry values: record `allowedValueCount` only. The 50-row cap applies to the record document only. `origins.requested` is the union of `requestedOrigins` across packages. Then add `luid`, `verification` and `verifiedAt` from tool results. Do not retype field lists by hand.
- `businessPreferences` (`{present, rules, tag}`) is the count of rules in `Resources/Agent/BusinessPreferences.md` at the last extraction; never the rules themselves.
- `narrative` (an object beside the schema keys) holds the text of the spec, design and provenance parts and the record tool's bookkeeping; `record_tool.py` writes it, and readers that do not know it ignore it (see `record-tool.md`).
- `iterations` is append-only. Never rewrite or delete an earlier entry; correct it with a new entry that says it supersedes `it-00N`.
- Increase `recordVersion` by 1 on every update.
- Unknown values are `null`, never an empty string or a guess.

***

## What counts as a significant iteration

Append an iteration and update both files when any of these happens:

1. A datasource is wired, swapped or removed.
2. The query changes (fields, filters, aggregation, limit).
3. The chart type, encodings or layout change.
4. An external origin is added or removed.
5. The app is packaged or published (record the workbook LUID and URL from the publish result).
6. The user states a new requirement, audience, or preference.

Do not append for typo fixes, color or spacing tweaks, renames with no behavior change, or repeated re-runs. In a live chat, several changes in one user turn make one iteration with several `triggers`. In an autonomous build, each significant step is its own iteration (`actor: "assistant"`, `direction: null`, tagged `confirmed-file` when the facts come from the extraction, `confirmed-tool` when they come from a tool result such as the publish step, otherwise `inferred`). `it-001` is the user's direction; scaffolding is not an iteration.

***

## Drift

Drift compares the datasource fields recorded in the XML with the live `get-datasource-metadata` result, per datasource.

- `removed`: in the record but not returned live. Highest risk; the app's query may break.
- Live size: compare `liveFieldCount` with `liveFieldCountBefore` (the previous check) and report the difference. Never list fields that are simply unwired as "added".
- `changed`: same name, different `datatype` or `role`. Compare these case-insensitively: the tool returns `REAL` and `MEASURE`, the XML `real` and `measure`.

Embedded datasources report no `role`; compare `datatype` only for them. Match by caption: the wiring script stores captions as field names, and the tool's `name` is the caption. Use the tool's `fieldName` only to tell apart two fields with the same caption. Unknown names that are calculations, groups, sets or bins in the record are workbook-only and not drift. Report the counts and list at most 20 names per category, then say how many more. Entry shapes in the JSON: `removed` is `[{"name": "", "caption": ""}]`; `changed` is `[{"name": "", "from": {"datatype": "", "role": ""}, "to": {"datatype": "", "role": ""}}]`.
