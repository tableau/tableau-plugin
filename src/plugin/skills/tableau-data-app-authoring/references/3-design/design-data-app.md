# Phase 3: Design the data app

Turn what Phases 1 and 2 settled into a complete, checked design. These steps work the same with any template and with no template. A template supplies a starting structure and its own practices; these steps decide everything else.

**Inputs:** the frame and datasource profile (Phase 1), the template with its confirmed inputs, and the token choice (Phase 2).

**Output:** two draft files in `$WORK/design/`, which Phase 4 copies into the workspace:

- `$WORK/design/DESIGN.md`, filled from [design-spec-template.md](design-spec-template.md)
- `$WORK/design/design-tokens.css`

Create the folder at the start of this phase (`WORK="$(mktemp -d -t dataapp)"; mkdir -p "$WORK/design"`), and reuse the same `$WORK` in Phase 4.

**Gate:** [verify-spec.md](verify-spec.md) passes. **Don't ask the user to confirm the spec**: the app is treated as an internal product. Say in one line what you are building (the template and variant, and the look) and go on to Phase 4. Show the spec and wait only if the user asked to review the design first.

You render everything yourself: there is no Marks card, Show Me, or Analytics pane. "Put the measure on position" or "grey the non-focal marks" means the SVG, Canvas, or DOM you write and the CSS you apply. Treat the guidance here as strong, well-argued defaults. Name the context when you depart, and remember the only decisive test is whether the intended viewer reaches the intended conclusion.

## Step 1: Prioritize information

Decide *what the app must say or answer* before deciding how to draw it.

Start from the Phase 1 question-to-field map and the template's confirmed inputs. List the items the app exists for. Their kind depends on who drives:

| Who drives | Items | The message |
|---|---|---|
| Viewer (exploratory) | Questions the viewer will bring, ranked by the action each answer enables | Often unknown in advance: the app answers the question as the viewer explores. The headline is the question, with a status line filled from the data |
| Author (storytelling) | The headline and the beats from the confirmed story | Known and fixed: state the answer up front |
| Viewer, with a model (what-if) | The decision, the outcome, and the questions offered (sensitivity, cases, goal seek, driver ranking) | Conditional: "if these levers are here, the outcome is …" |

For each item, record the decision or action it enables, and its status (`supported`, `assumed`, or `blocked`). A blocked item is reframed, proxied, or dropped, never invented.

- **The "so what?" test.** If an item has no answer to "so what would I do with this?", cut it. A pile of correct charts with no purpose is clutter.
- **Rank, then limit.** Keep the items the audience's attention and the pane can hold. The rest go behind detail on demand, onto another page, or out.
- **Context makes a number meaningful.** Each item names its comparison (a target, prior period, baseline, or peers), or says there is none.

**Output:** DESIGN.md `## Priorities`.

## Step 2: Compose the page

Turn the ranked items into regions.

1. **Start from the structure.** With a template, start from its Layout table: its parts become regions, and its practices apply. With no template, derive the regions from the items using the principles below and [layout-and-interaction.md](layout-and-interaction.md).
2. **Give each region a stable id** (`primary-view`, `slide-2-visual`, `levers`, …) and one job: the item it answers or proves, or the context it gives. The ids are used in code, so keep them short and lowercase.
3. **Place by priority.** The highest-priority item comes first in the reading order and gets the most space. Nothing lower priority sits above it on first view.
4. **Group by item.** Put the views and controls for one question or claim together, using whitespace and alignment rather than heavy borders. Like data gets the same mark type and colors everywhere.
5. **Disclose progressively.** Open on what most viewers need. Narrowing, drilling, and row-level detail come on demand (selection, an expanding panel, a detail view, an appendix).
6. **Match interaction to who drives.** Viewer-driven apps give controls for the questions they serve, and nothing else. Author-driven apps keep interaction light and the order fixed. Every control earns its place by supporting a likely decision.
7. **Plan the states and the sizes.** Each region needs loading, empty, and error states, and a stated reflow for narrow and wide panes ([layout-and-interaction.md](layout-and-interaction.md)).
8. **Name the joins** when templates are combined: what the viewer meets where one part hands over to the next.

**Output:** DESIGN.md `## Regions`, plus `## Controls and state`.

## Step 3: Map to data

For every region that shows data, define the queries that feed it.

- One **query id** per query (`q_sales_by_region`), with its datasource (by caption), fields, aggregations, filters, sort, grain, and limit.
- **Which state it depends on**: the filters, selection, levers, or step that change its result. Phase 4 re-runs exactly these queries when that state changes.
- Query at the grain the view draws. Aggregate and derive in the query, not in JS. Never pull a full table to the client to group it, and load row-level detail only when a detail view opens.
- Fields must be `COLUMN` fields from the Phase 1 profile, or be marked `assumed` or `unverified` with their fallback. A sensitive field needs the user's confirmation.
- Add what the template's `## Spec sections` asks of the Data map (what-if, for example, tags every figure `observed`, `override`, or `calculated`).
- Several datasources are queried separately and combined in `app.js`. There is no blending or joins.

**Output:** DESIGN.md `## Data map`. The union of the fields becomes `Resources/DATA-CONTRACT.md` and the wiring descriptor in Phase 4.

## Step 4: Select views

For each region, choose the form that answers its item, following [chart-selection.md](chart-selection.md):

- the chart or form, and why it fits the task and the data shape;
- the encodings (what goes on position, color, size), sort, and benchmark or reference;
- the title, and any annotation or callout;
- the label plan: which labels show, their type role, and what happens when they don't fit ([chart-design.md](chart-design.md));
- the interaction: the tooltip (field order, formats, comparison), hover, selection, and keyboard ([chart-design.md](chart-design.md), Default interactivity);
- the caveat that would invalidate the choice.

**Titles follow the message.** When the answer is known and stable (storytelling, a fixed finding), the title states it as a sentence: "West drove 60% of Q3 growth". When the answer changes as the viewer explores, the title names the question or the measure, and a status line or annotation filled from the data states the current answer. A title never contains a typed number.

**Output:** DESIGN.md `## Views`.

## Step 5: Specify the tokens

Build `$WORK/design/design-tokens.css` from the Phase 2 choice, following [design-system.md](design-system.md):

- **A preset:** copy the library's `tokens.css` from its folder under [design-tokens/](../2-discover/design-tokens/routing.md) verbatim, and follow its `library.md` (provisional values, known weak spots).
- **Described** or **file:** start from the default preset and change the values by role, as design-system.md, Deriving values, says. A described look follows [custom-design-system.md](custom-design-system.md): write the visual thesis first, then derive the values from it.

Then apply the design-system rules to the views from Step 4: which marks are the neutral grey and which get the accent, the status colors and their non-color cues, the categorical, sequential, or diverging palette for each view, and the type role of each text element, on the template's scale or the default scale (design-system.md, Type hierarchy). Check contrast for every color you generated or mapped.

**Output:** `$WORK/design/design-tokens.css`, and DESIGN.md `## Look`.

## Step 6: Create the spec

Fill [design-spec-template.md](design-spec-template.md) into `$WORK/design/DESIGN.md`: the header lines from Phase 2, the frame, and the outputs of Steps 1–5, plus the Story for a storytelling template and every section in the template's `## Spec sections`, the assumptions, and the open items. Record everything the user didn't say as an assumption.

The user's own instructions win over any template default. If a request contradicts a template (a deck with two charts per slide), follow the request, keep the rest of the template, and note the departure.

## Step 7: Verify the spec

Run [verify-spec.md](verify-spec.md) against both files. Fix every failure in the files before Phase 4, and tell the user about any value you changed from what they gave (a brand color adjusted for contrast, for example).

## Sources

The design guidance in this phase draws on Cleveland & McGill, Bertin, Tufte, Few, Knaflic (*Storytelling with Data*), Cairo (*The Truthful Art* / *How Charts Lie*), the Minto Pyramid, Shneiderman's mantra, Gestalt principles, and Lisa Charlotte Muth's color guide (Datawrapper), re-expressed for a custom-rendered web data app. Field design references by Jon Plax are used with permission.
