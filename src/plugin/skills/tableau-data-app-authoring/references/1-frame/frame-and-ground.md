# Phase 1: Clarify frame and ground

Settle who the app is for and what the data can support, before any template is offered. Phase 2 routes on what this phase finds, and Phase 3 builds on it.

**Output (held in the conversation):** the frame, the datasource profile, and a first list of candidate questions with a question-to-field map. Nothing is written to disk yet.

## 1. The frame

Collect or infer:

- **Purpose:** what the app is for.
- **Audience:** who uses it.
- **Decision:** what they will decide or do with it.
- **How it will be seen:** presented live, read alone, or checked regularly.

Useful but optional: primary device, pane size, brand or accessibility constraints, an existing design to match, and page count.

Ask only what the conversation hasn't answered, all in **one message**, with a suggested answer for each so "skip" works. Reuse datasources, workbooks, and findings already in play. Don't re-ask.

> Example: "Who will use this, what should it help them decide, and will it be presented, read alone, or checked regularly? My guess: regional managers, deciding where to focus next quarter, checked weekly."

## 2. Find the datasource

Use the one the request names. If it names none and more than one could fit, ask which, in one short question. Never choose among other people's datasources: the list can't tell you which are the user's.

Use `list-datasources` (follow pagination for the requested scope), and get metadata by stable identifier when possible. Exact name, project, and owner can tell candidates apart. Don't show stable IDs to the user unless they help.

With **no datasource to profile** (the user supplies a file to embed, or has no data yet), see Other inputs below. A request that simply doesn't name its datasource is not this case: find it first.

## 3. Profile it

Use `get-datasource-metadata` and aggregates from `query-datasource`: how many periods a time field covers, how many distinct values a dimension has, and whether a measure has a headline number.

- Keep only fields with `columnClass: "COLUMN"`. Calculated and other fields aren't safe to build on until they are checked.
- **Never sample rows.** Row-level data can hold personal or sensitive values that don't belong in the conversation.
- If a query is rate limited, retry once after a short pause. Then continue on what you have and say which facts you couldn't check.
- If a field looks sensitive (names, contact details, identifiers, health or pay data), leave it out of your profiling queries and out of the app, and confirm with the user before using it. Grouping or counting by it counts as using it.

Classify only what the response supports:

- DATE/DATETIME can support time views, subject to grain and completeness.
- Numeric types may be measures, identifiers, codes, or quantities. Verify the semantic role.
- Strings may be categories, labels, IDs, or encoded dates or numbers. Names alone are weak evidence.
- A geographic role supports a map only when location is central to the question and coverage is suitable. The sandbox has no mapping library, so a dot map needs latitude and longitude. Otherwise use ranked bars.
- Formulas may enable KPIs or filters. Inspect their semantics before building on them.
- Relationships and logical tables help identify grain and duplication risks, but they don't prove row-level behavior.

Metadata commonly omits distinct counts, distributions, row counts, target values, data latency, and query performance. Mark these `unknown` unless another authorized source provides them.

## Other inputs

- **A file to embed** (CSV or spreadsheet): inspect headers and inferred types, and prefer aggregates to rows. Don't copy row-level values into the conversation or into `Resources/`. Say whether cardinality and grain were measured or inferred.
- **A verbal schema:** keep facts the user supplied apart from design assumptions.
- **No data yet:** define a required-field checklist, make the design conditional on it, and mark everything `assumed`.

## 4. Question-to-field map

Draft the candidate questions the frame implies and map each one. Phase 2 uses the map to route, and Phase 3 ranks and finalizes it.

| Item | Required evidence |
| --- | --- |
| Decision | The action the answer enables |
| Measure | Field or calculation, and its aggregation |
| Dimension | Grouping or comparison field |
| Time | Field and grain, if applicable |
| Benchmark | Prior period, target, baseline, or none |
| Data grain | Row or entity level, and any duplication caveat |
| Status | `supported`, `assumed`, or `blocked` |

If a question is blocked, offer options: add a field, define a transparent calculation, use a justified proxy, or reframe the question. Never silently invent a target or a business definition.

### Unverified requested fields

If the user names a field or business concept that the schema doesn't confirm, don't treat the name as evidence that the field exists. Record it as `unverified`, and keep the design useful with two branches:

1. **If confirmed:** the KPI, chart, filter, comparison, or calculation that would use the field, with its required type and grain.
2. **Current fallback:** an observed field or transparent proxy when one is defensible. Otherwise omit the element and say which decision stays unsupported.

Apply this separately to each missing concept. For example, an unverified quota may conditionally support attainment while the current design uses a prior-period comparison. Don't invent values, thresholds, or business definitions for either branch.

## Skip

- **The app already exists:** read its `Resources/` docs instead (see SKILL.md, Entry points).
- **The run is unattended** (scheduled or headless, nobody can reply): infer the frame from the request, mark it `assumed`, and continue. In a normal conversation, send the questions and wait. The user being busy is not "nobody there".
