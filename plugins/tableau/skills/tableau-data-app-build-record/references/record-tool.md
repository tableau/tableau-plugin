# Record Tool Reference

Read this before the first write. `scripts/record_tool.py` writes, renders, checks and reads every record, so the files come out the same in every session. You decide what to say and which tag fits; the script handles the format, the schema, sorting, caps, escaping, tag counts, hashes, record versions and the checks.

Run it as `python3 -I "[skill folder]/scripts/record_tool.py" <command> ...`. On Windows use `py -3 -I` or `python -I`. It uses only the Python standard library, reads only the paths you give it, writes only the paths you give it, and never contacts Tableau or the network. Save Tableau tool results to JSON files first, then pass the file paths in.

Exit codes: `0` ok, `1` a validation check failed, `2` bad input (one line on stderr says what). A refused command changes nothing.

***

## Where the working record lives

Use the standalone copy as the working record: `[output folder]/[safe App Name] - build-metadata.json`. `init` prints the exact file names; they replace any of `<>:"/\|?*` in the app name with `-`. `render` rewrites the working record and both copies together, so they stay byte-identical. Do not repeat local folder paths to the user; name the files.

```
REC="[output folder]/[safe App Name] - build-metadata.json"
TOOL="[skill folder]/scripts/record_tool.py"
EXT="[skill folder]/scripts/extract_twb_metadata.py"
```

***

## Commands

| Command | Use it for | Key options |
|---|---|---|
| `init` | The first record for an app, or a baseline rebuilt from an existing workbook | `--record`, `--app`, `--extract`, `--direction-file`, `--decision`, `--platform`, `--source-kind`, `--baseline`, `--publish-luid`, `--published-url` |
| `iterate` | Every significant iteration after the first | `--actor user\|assistant`, `--triggers`, `--tag`, `--extract` (omit for narrative only), `--direction-file`, `--change`, `--decision`, `--date`, `--publish-luid`, `--published-url` |
| `note` | Intent, audience, next steps, decisions, gotchas, open items, known gaps, access, redaction counts, which datasource a query-time calculation reads | `--notes notes.json` (format below) |
| `adopt` | A record another session wrote or last updated: take the narrative from its record document (`[App Name] - Build Record.md`, the `build-record.md` from `unpack`, or an older `BUILD.md`) | `--build-md`, `--no-build-md`, `--force` |
| `status` | A datasource that could not be grounded | `--caption`, `--value unverified\|not-yet-published`, `--reason` |
| `ground` | Merge saved `get-datasource-metadata` results into one datasource | `--caption`, `--metadata` (repeat per batch of 50), `--luid`, `--embedded`, `--full`, `--date` |
| `render` | Write the record: its block in each of `Resources/SPEC.md`, `DESIGN.md`, `DATA-CONTRACT.md` and `CHANGELOG.md` plus `Resources/build-metadata.json`, and the standalone copy (to stdout when no folder is given) | `--workspace`, `--standalone-dir` |
| `validate` | Validation checks 1 to 7 | `--build-md` (the standalone document), `--extract`, `--workspace`, `--narrative-only` |
| `frame` | The Resume, Handoff or Governance answer, with the staleness line and the provenance footer | `--frame`, `--extract`, `--build-md`, `--rebuilt` |
| `unpack` | The record embedded in a `.twbx`, written to a folder | `--extract`, `--out-dir` |

- `--triggers` is a comma list of `datasource`, `query`, `chart`, `origin`, `package`, `publish`, `requirement`.
- `--decision` is `"text|why|tag"` and can repeat.
- In a live chat on this host, leave `--platform` at its default `unknown` (it is for agents other than Claude); a pasted ChatGPT export is `--platform chatgpt --source-kind pasted-export`, and a pasted Claude export is `--platform claude --source-kind pasted-export`.
- `--direction-file` holds the user's message. The script redacts it, puts it on one line, cuts it to 40 words and adds the redaction counts to the record. It is used only with `--actor user`.
- `--date` is `YYYY-MM-DD`, or `unknown` (stored as null, shown as `unknown`). The default is today.
- `--published-url` is the view URL from the publish result or `get-workbook`. The script refuses anything that looks like a download link.

**Another session's record.** Every write command (`iterate`, `note`, `status`, `ground`, `render`) refuses a record that another session wrote or updated since this tool last saved it, with "written or updated by another session". Run `adopt --build-md [its BUILD.md]` once (or `--no-build-md` if there is none), then continue. This keeps a Claude session's newer narrative from being overwritten.

**Record versions.** `iterate` adds 1. A `ground`, `note` or `status` since the last `render` adds 1 at the next `render`. One update is one version, however many commands it took.

***

## Typical sequences

**Record (first write).**

```
python3 -I "$EXT" twb "[workspace or .twbx]" --out "[scratch]/xml.json"
python3 -I "$TOOL" init --record "$REC" --app "[App Name]" --extract "[scratch]/xml.json" \
  --direction-file "[scratch]/it001.txt" --triggers requirement --decision "[decision]|[why]|from-transcript"
python3 -I "$TOOL" ground --record "$REC" --caption "[datasource caption]" --metadata "[scratch]/ds1.json" --luid [luid]
python3 -I "$TOOL" note --record "$REC" --notes "[scratch]/notes.json"
python3 -I "$TOOL" render --record "$REC" --workspace "[workspace]" --standalone-dir "[output folder]"
python3 -I "$TOOL" validate --record "$REC" --build-md "[output folder]/[safe App Name] - Build Record.md" --extract "[scratch]/xml.json" \
  --workspace "[workspace]"
```

Leave out `--workspace` (in `render` and `validate`) when the user chose "standalone only" or there is no workspace. With no workbook yet, leave out `--extract`; `xml` stays null and checks 3 and 5 are skipped.

**Update.** Re-extract only when a workspace file changed this turn, then:

```
python3 -I "$TOOL" iterate --record "$REC" --actor assistant --triggers query,chart --tag confirmed-file \
  --extract "[scratch]/xml.json" --change "[what changed]"
```

It prints the line to end the turn with: `Build record updated (it-[n]): [k] fields, [m] calculations, [o] origins changed.` For several iterations in one turn, report the first and last id. Without `--extract` it prints `narrative only`; validate with `--narrative-only` then. A datasource that was `confirmed-tool` becomes `unverified` ("fields changed since the last check") when its used fields change; ground it again.

**After a publish.** `iterate --actor assistant --triggers publish --tag confirmed-tool --publish-luid [luid] --published-url [view url]`. Datasources marked `not-yet-published` become `unverified` until you ground them.

**Ground.** Save each `get-datasource-metadata` result to a file (the bare result, or the MCP envelope `{"content": [{"type": "text", "text": "..."}]}`), then:

```
python3 -I "$TOOL" ground --record "$REC" --caption "[datasource caption]" --metadata "[scratch]/ds1-a.json" --metadata "[scratch]/ds1-b.json" --luid [luid]
```

- Add `--embedded` for an embedded copy: datatype only; the Verified column says role is not reported.
- Add `--full` when you fetched every field without `fieldNames`.
- The script stores `liveFieldCount`, sets `drift` with `removed` and `changed`, and treats unknown calculations as workbook-only (not drift).
- For a caption in more than one logical table it uses `fieldName` to pick the field. When that is still ambiguous, it compares nothing for that field and notes it.
- It never copies parameter values.
- It prints the counts, up to 20 names per category (changed ones as `from` to `to`), the workbook-only names and the live field count.
- It refuses a file with no fields and no `mcp.resultInfo`, such as an error message or an empty object.
- A datasource counts as checked only when the results cover every used field (found, or reported unknown). Pass every batch; with one missing, it stays `unverified` with "partial check: n of m used fields".

**Retrieve, record present.**

```
python3 -I "$EXT" twb "[.twbx]" --out "[scratch]/xml.json"
python3 -I "$TOOL" unpack --extract "[scratch]/xml.json" --out-dir "[scratch]/embedded"
python3 -I "$TOOL" frame --record "[scratch]/embedded/build-metadata.json" --extract "[scratch]/xml.json" --frame resume
```

For a record another session wrote, add `--build-md [scratch]/embedded/build-record.md`: `frame` then reads its narrative in memory and writes nothing. The first line of `frame` says whether the record is current, re-saved only, app code changed, or facts changed, and a record on an older schema says so. The last line is the provenance footer. Show both. Resume is at most 12 lines: intent, current state, the first 2 next steps, the first 2 open items (with the totals), and the last 3 iterations.

**Retrieve, record absent.** Rebuild into the scratch folder, never over an existing record:

```
python3 -I "$TOOL" init --record "[scratch]/rebuilt.json" --app "[App Name]" --extract "[scratch]/xml.json" --baseline \
  --triggers publish --publish-luid [luid]
python3 -I "$TOOL" frame --record "[scratch]/rebuilt.json" --frame handoff --rebuilt
```

For a local `.twbx` that was never published, use `--triggers package` and no LUID. Save it with `render --standalone-dir` only if the user asks.

**Updating a record another session wrote.** `adopt --build-md [its record document]` once before the first write. It keeps the narrative lines that session wrote (intent, extra state lines, next steps, layout, setup, dependencies, decisions not already in the iterations, gotchas, access, known gaps). It skips lines the renderer would produce anyway, so they stay current. Records from schema 1.0 to 1.2 are upgraded to 1.3 on the first write.

***

## notes.json

Every key is optional. Text is redacted and put on one line on the way in. Give a tag wherever the format asks for one.

```
{
  "intent": {"text": "One sentence", "tag": "from-transcript"},
  "audience": {"text": "Who uses it", "role": "operational", "tag": "from-transcript"},
  "currentStateExtra": [{"text": "At most two lines", "tag": "inferred"}],
  "nextSteps": [{"text": "Publish to Personal Space", "tag": "from-transcript"}],
  "decisions": [{"text": "Bar chart by channel", "why": "easier to compare", "tag": "from-transcript"}],
  "gotchas": [{"text": "The date filter needs a fiscal year", "tag": "inferred"}],
  "openItems": [{"text": "Confirm the ROAS target", "owner": "marketing lead", "tag": "from-transcript"}],
  "resolveOpenItems": ["exact text of an open item that is now done"],
  "appCalculationDatasources": {"Margin": "Sales Published"},
  "knownGaps": ["extract not included"],
  "workspaceLayout": "text", "setup": "text", "dependencies": "text",
  "access": "Personal Space; permissions not retrieved",
  "sourceOfDirection": "agent chat", "workbookStatus": "local package [file name]",
  "sources": [{"platform": "chatgpt", "kind": "pasted-export", "capturedAt": "2026-12-11", "messageCount": 40}],
  "redactions": {"email": 1, "bearer-token": 1}
}
```

- `note` replaces a key you send and keeps the others. Send the whole list when you change one (for example all next steps).
- Intent, audience and open items you add are tagged `inferred`, `from-transcript` or `from-docs`. Decisions need `text`, `why` and a tag.
- The extractor's open items (tagged `confirmed-file`) are rebuilt from the facts. Do not add them by hand. A query-time calculation whose `[fields]` only one datasource holds is attributed to it automatically; the rest share one open item. To clear "datasource for the query-time calculation [name] not determined", set `appCalculationDatasources`; the caption must be one of the record's datasources.
- Owners are roles ("app builder", "datasource owner"), never a person's name.
- `redactions` adds the counts the `redact` command printed for a transcript; send them once per transcript. Direction files are counted automatically.
- Leave `sourceOfDirection`, `workbookStatus` and `access` out unless you have something more specific than the defaults the script writes.

***

## The layout in `Resources/`

`render --workspace` writes four blocks and one data file:

| Doc | Block |
|---|---|
| `Resources/SPEC.md` | The record header and Resume here |
| `Resources/DESIGN.md` | Handoff for the next developer, with the query-time calculations |
| `Resources/DATA-CONTRACT.md` | Governance and review, then Provenance and gaps |
| `Resources/CHANGELOG.md` | Direction log |
| `Resources/build-metadata.json` | The whole record as data |

Each block sits between `<!-- build-record:start ... -->` and `<!-- build-record:end -->`. `render` replaces only that span, appends a block to a doc that has none, and creates a missing doc with a one-line title. A doc with more than one start or end marker is refused (exit 2). The standalone `[App Name] - Build Record.md` is the four blocks joined under one title; `validate --workspace` checks that each block equals its part of it, and that `Resources/build-metadata.json` equals the standalone JSON.

For an app built before Claude 1.8.0 or Codex 1.2.0, `unpack` reads `Resources/.agents/build-record/`, and the first `render` after `adopt` writes the new layout and says once that the old folder no longer ships. It leaves the old folder as it was.

## Business preferences

```
python3 -I "$TOOL" prefs --workspace "[workspace]"                                   # count the rules
python3 -I "$TOOL" prefs --workspace "[workspace]" --add "Fiscal year starts in February"    # show what would be added
python3 -I "$TOOL" prefs --workspace "[workspace]" --add "Fiscal year starts in February" --confirmed   # after the user's yes
```

The rule becomes one `# ` heading at the end of `Resources/Agent/BusinessPreferences.md`, after its front matter. The script refuses a duplicate, a rule over 200 characters, and anything matching a secret or personal-data pattern, and warns above 10 rules (a guard of this skill's own, because Tableau drops preferences past its count and size limits). It creates the file at that exact path if it is missing, and never renames, reorders or rewrites what is there.

## The `narrative` key

`build-metadata.json` follows schema 1.3 exactly, plus one object, `narrative`. It holds:

- the text of the spec, design and provenance parts;
- `verificationNotes`, the reason shown next to a datasource's verification;
- `tool`, the script's own bookkeeping (`syncedRecordVersion`, `renderedVersion`, `pending`).

The Claude version (1.7.0 and later) and the Codex version run this same script and share the `narrative` key. Records written before Claude 1.7.0 hold the narrative only in their `BUILD.md`; `adopt` brings it into `narrative`. Items adopted from an earlier `BUILD.md` carry `"tag": null`, because their text already ends with its tag.

***

## What the script does not do

- It does not decide tags, intent, reasons or which iteration is significant. You do.
- It does not call Tableau. You call the MCP tools and save their results.
- It does not package or publish. `tableau-data-app-authoring` does, with its own explicit-yes step.
- It does not edit the app. It writes only its own blocks (between the markers) in the four `Resources/` docs, `Resources/build-metadata.json`, one business-preference heading after a yes, the two standalone files, the working record, and the `unpack` output folder. It never changes text outside the markers, `Resources/README.md`, or an older app's `Resources/.agents/` folder.
