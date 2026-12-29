# Verify the spec

The gate between Phase 3 and Phase 4 (Step 7). Check `$WORK/design/DESIGN.md` and `$WORK/design/design-tokens.css` against every item below. Fix each failure in the files and re-check. Don't start Phase 4 with a failure open.

Run this again before re-packaging an app whose design changed.

Report in one short block to the user: what you fixed that changes what they gave you (a brand color adjusted for contrast, a question dropped because the data can't answer it). Don't list the passes.

## DESIGN.md: header

- [ ] `Template:` is a template's `name` from its frontmatter, or `none`. It is not an alias, label, category, or variant.
- [ ] `Variant:` is present when the template has `variants`, is one of them, and is absent otherwise.
- [ ] `Combined with:` lists only template names (or `none`), and each join is named in Regions.
- [ ] `Design system:` is a preset name, `custom`, or `none`. `Tokens source:` is `preset` for a preset name, `described` or `file` for `custom`, and absent for `none`. `Theme:` is present unless the design system is `none`.

## DESIGN.md: content

- [ ] **Every priority is served.** Each item in Priorities has at least one region whose Job names it. Each region serves an item or gives context for one ("so what?" holds).
- [ ] **No invented answers.** No `blocked` item has a region. `assumed` and `unverified` items say their fallback.
- [ ] **Every data region is fed.** Each region that shows data has at least one query in the Data map and one row in Views. Every query feeds at least one region.
- [ ] **Fields are real.** Every field in the Data map is a `COLUMN` field in the Phase 1 profile, or is marked `assumed` or `unverified`. No sensitive field is used without the user's confirmation.
- [ ] **State is complete.** Every state in Controls and state names the queries it re-runs (or none, for UI-only). Every query's "depends on state" appears in that table.
- [ ] **Controls fit the data.** The control type matches the distinct-value count (layout-and-interaction.md). A reset exists when more than two controls change the view. Every action defines what happens on clear.
- [ ] **States and sizes.** Every data region has loading, empty, and error states. The narrow-pane behavior is stated.
- [ ] **Provenance.** The datasource name and as-of time appear in some region.

## DESIGN.md: template inputs

- [ ] **The template's own checks:** every item in the **Checks** list of its `## Spec sections` ([templates/routing.md](../2-discover/templates/routing.md), Body sections), for the lead template and each combined one. A template with no such section adds none.
- [ ] **Storytelling:** a Story section with a headline, the beat count the template's `## Inputs to confirm` sets (3–5 by default), each beat with a query that was validated, at least one limit, and "Confirmed by user: yes" (or "assumed" on an unattended run). Each beat maps to a region.

## DESIGN.md: views

- [ ] No blocked form: no 3D, no pie with more than 5 slices or outside the pie gate, no dual axis without a stated reason, no non-zero bar baseline, no alphabetical sort on a rank.
- [ ] Warn-list forms (6+ line series, lines across unordered categories, radar, gauges, a table for a pattern question) have a stated reason.
- [ ] Categorical color is used for at most 7 categories, with the rest grouped as "Other".
- [ ] **Titles:** a title states an answer only when the answer is fixed (storytelling or a stable finding). Otherwise it names the question or measure, and a data-filled status line carries the answer. No title, annotation, or story text contains a typed number.
- [ ] Every view names its benchmark (or "none"), its label plan, and its interaction ([chart-design.md](chart-design.md)).
- [ ] **Labels fit the space.** For each bar, row, or column view, the item count fits the piece at the label size (chart-design.md, Fit before you draw), or the label plan says how it is cut (top N, truncation, a second slide).

## design-tokens.css

- [ ] **Core tokens defined.** Every core token ([design-system.md](design-system.md), Tokens) is defined in `:root`. Every other `--da-` name the spec references is defined in the file too, and the look's own tokens are listed in DESIGN.md `## Look`.
- [ ] **Themes.** For `Theme: both` or `dark`, both dark blocks (the media query and `[data-theme="dark"]`) re-value surface, panel, text, muted text, border, grid, and zeroline, plus any optional color or shadow token the look defines.
- [ ] **Preset copied verbatim** when `Tokens source: preset`. For `file`, the top comment names the source file.
- [ ] **Contrast, in every shipped theme.** List each pair and its ratio: `color-text` and `color-text-muted` on `color-surface` and on `color-panel` (≥ 4.5:1); `color-accent`, `color-neutral-mark`, the status colors, and each `series-*` used on `color-surface` (≥ 3:1, or the view labels or outlines those marks directly).
- [ ] **Status pairs.** `good`, `warn`, and `bad` are distinguishable from each other, and each is paired with a non-color cue in the Views.
- [ ] **Ramps are ordered.** `seq-1` … `seq-5` increase steadily in darkness (light theme). `div-3` is the neutral midpoint, and the two sides are distinguishable.
- [ ] **No remote fonts or assets.** No `@import` or `url()` to another host.
- [ ] **A described look has a thesis** (`Tokens source: described`, or restyling `Design system: none`). `## Look` opens with a visual thesis, and the values follow from it: the neutrals share one temperature, there is one dominant tone and one accent, the thesis names its typography, palette, layout system, and one atmospheric or graphic device, and it fits the brief's occasion, audience, mood, and density. The thesis is written for this app, not reused from an example in [custom-design-system.md](custom-design-system.md). Any "probable answer" from step 4 of [custom-design-system.md](custom-design-system.md) that the look uses has a reason in DESIGN.md.
