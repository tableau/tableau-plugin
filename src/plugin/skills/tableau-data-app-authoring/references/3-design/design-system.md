# Design system

The look of every data app: named tokens for color, type, space, shape, motion, and chart furniture, and the rules for using them. Phase 3, Step 5 uses this file to build `design-tokens.css` and to apply color and type to the views. Phase 4 wires the file into the app ([author-app.md](../4-build/author-app.md), Wire the tokens).

Templates decide layout. This file decides how it looks. Specs and code reference tokens by name, and chart code reads them at render time, so a theme change reaches every view.

Whatever the source, the result is **one CSS file with the names below**: `$WORK/design/design-tokens.css` in Phase 3, then `content/src/design-tokens.css` in the package. It is the only place token values live.

## Style layers

An app has two kinds of parts, and three layers decide how they look.

- **Content** is everything the app draws for the spec: titles and text, KPI figures, charts and everything that belongs to a chart (its labels, legend, annotations, and its **chart tooltip**, the tooltip of a data mark), controls, and the loading, empty, and error states. Content is styled by layers 1 and 2.
- **The shell** is a ready-made frame a template ships around the content, with its own HTML, CSS, and JS in the template's `resources/`. To find out whether a template has one, look for a `## Shell` section in its template.md: that section names the shell's files, how to wire them, and which parts are content. With no such section, there is no shell and layer 3 doesn't apply. The shell is layer 3.

| Layer | What | Decides | Applies to |
|---|---|---|---|
| **1. Style** (final say) | The app's `design-tokens.css` (the preset the user chose, the look they described, or their file), the rules in this file, and [chart-design.md](chart-design.md) | Families, colors, surfaces, borders, shadows, radii, spacing, motion; the type roles and cadence; how each chart element and the chart tooltip use them | All content |
| **2. Template** | The template's Typography section and any content CSS it ships in `resources/` (its `## Shell` section says which files are content) | The type scale (each role's size, weight, case, and tracking; the number of tiers, the largest size, the floor; the density budget) and the layout. Never a family, color, border, or shadow | The content of an app on that template |
| **3. Shell** | The template's shell files, as shipped | Its own look (its interface font, sizes, and the knobs its `## Shell` section lists) and behavior | Only the shell |

How they combine:

- **Layer 1 has the final say.** Everything in the app's own CSS (`styles.css` and the chart code) uses its tokens and roles. Layer 2 sets each role's size, weight, case, and tracking, and the layout, and nothing else: it never picks a family, color, border, or shadow; those come from the tokens. When a template treats a role (uppercase eyebrows, say), every element in that role gets it, chart text included. When layer 2 is silent, the default scale below applies.
- **The user's explicit request wins over every layer.** A size, color, or treatment the user asked for is kept, and recorded in DESIGN.md.
- **The shell is used as shipped.** Copy its files and don't restyle them, unless the user explicitly asks for a change to the shell (or the template lists a knob for it). It is not content: the content rules and the content checks in [verify-app.md](../4-build/verify-app.md) don't apply to it. It keeps its own look: its interface font, its sizes, and whatever its CSS reads, as shipped. Don't restyle it to match the content, and don't style content to match it.
- **Content never inherits from the shell.** Content that has to sit in the shell's DOM, such as a chart tooltip placed outside a scaled stage, sets its own family, sizes, and colors from layers 1 and 2. Otherwise it picks up the shell's interface font and reads as part of the frame.
- **Other tooltips are not chart tooltips.** A help tooltip on a content control is content (layer 1, Body or Meta). A tooltip on a shell button is shell.

## Token contract

Prefix `--da-`. These are the only names guaranteed to exist.

| Group | Tokens | Role |
|---|---|---|
| Surfaces and text | `color-surface`, `color-panel`, `color-text`, `color-text-muted`, `color-border` | Page, cards and slides, titles and values, secondary text, hairlines |
| Marks | `color-accent`, `color-neutral-mark` | The one highlight hue; the grey for every non-focal mark |
| Status | `color-good`, `color-warn`, `color-bad` | Fills for status marks; always paired with a label or icon |
| Chart furniture | `color-grid`, `color-zeroline`, `color-axis`, `color-reference` | Gridlines, the zero line (draw it dotted), axis lines, target and benchmark lines |
| Categorical | `series-1` … `series-7` | Distinct hues in a fixed order; at most seven, group the rest as "Other" |
| Sequential | `seq-1` … `seq-5` | One-direction magnitude, light to dark |
| Diverging | `div-1` … `div-5` | Two directions from a meaningful center; `div-3` is the neutral midpoint |
| Tooltip and elevation | `tooltip-bg`, `tooltip-text`, `tooltip-border`, `shadow-card`, `shadow-popover` | Tooltip surface and the two shadows. Containers are flat (`shadow-card` is `none`) |
| Loading | `color-skeleton` | Skeleton placeholder fill |
| Type | `font-fallback`, `font-text`, `font-title`, `font-story`, `font-label`, `font-display`, `text-caption`, `text-body`, `text-heading`, `text-title`, `text-display`, `weight-light`, `weight-regular`, `weight-medium`, `weight-bold`, `leading-tight`, `leading-normal` | Families by role, size roles, weights, line heights |
| Space and shape | `space-xs` … `space-xl`, `radius-sm`, `radius-md` | Gaps and padding; corner radii |
| Motion | `dur-fast`, `dur-base`, `dur-slow`, `ease-out` | Durations and easing |

**Themes.** Light values live in `:root`. Dark overrides live in two blocks: the `prefers-color-scheme: dark` media query and the `[data-theme="dark"]` rule. Both themes give values for the roles the dark blocks re-value: surface, panel, text, muted text, border, grid, zeroline, tooltip, and skeleton.

## Deriving values

Phase 2 recorded the source ([design-tokens/routing.md](../2-discover/design-tokens/routing.md)):

- **`preset`:** copy the preset file verbatim. Don't edit values to taste. For the `tableau` preset, the `[EXT]` values (status, space, ramps, motion) are provisional. Say so once, and don't present them as final.
- **`described`:** design the look first, as [custom-design-system.md](custom-design-system.md) says (a visual thesis, then the values that follow from it). Then copy the default preset and change the *values* to that look. Keep every name. Say which values now differ from the default.
- **`file`:** read the user's file (CSS variables, a design-token JSON or YAML, or a brand guide) and map its values onto the contract **by role**: their background to `color-surface`, their body text to `color-text`, their primary or brand color to `color-accent`, their fonts to the `font-*` families, and so on. A name the file already gives as `--da-*` is used as is. A role the file doesn't cover keeps the default preset's value. Put a one-line comment at the top naming the source file, and record in DESIGN.md which roles came from the file and which stayed default. Don't ship the user's file itself: the app loads only `design-tokens.css`.
- **Tooltip and elevation follow the look.** Unless the source gives them, derive the tooltip tokens from the rest of the look rather than leaving the default: `tooltip-bg` is the panel or surface color, `tooltip-text` is `color-text`, `tooltip-border` is `color-border`, and `shadow-popover` matches how the look uses depth (a flat or editorial look gets `none` and relies on the hairline border).
- **One theme given, both wanted:** derive the other (dark surfaces and text, the same accent) and say so. One theme given and chosen alone: no derived theme is needed.

## Rules

- **Tokens by name, never raw colors**, in app or template CSS or JS (except inside `design-tokens.css`). A raw color can't be re-themed and breaks dark mode.
- **Only listed tokens.** A guessed name resolves to nothing, so the property is silently dropped. If a role is missing, say so instead of inventing a name.
- **Grey plus one accent.** Default marks to `color-neutral-mark`, and spend `color-accent` on the mark that carries the insight. One accent bar among eleven grey ones communicates the ranking at a glance; twelve colors communicate nothing. Use one attribute for the pop-out: color *and* shape together forces a slow search.
- **Palette type matches the data.** `series-*` only when distinct categories are the point; `seq-*` for one-direction magnitude; `div-*` for two directions from a meaningful center, with the midpoint pinned to the real center (zero for profit, not the data average). Never use hue for ordered data.
- **Semantic direction depends on the metric.** An increase may be unfavorable (cost, incidents, latency). Choose `good` and `bad` by the favorable direction, not by the sign.
- **Status is never color alone.** Pair `good`, `warn`, and `bad` with a word, a sign, or an icon. Never encode meaning by red versus green alone.
- **Consistent categories.** A category keeps its color in every view. Assign colors by value, not sort order. The most important category gets the most prominent color. "Other" and baselines are grey.
- **Selection.** Mark a selection with `color-accent` against `color-neutral-mark`, plus an outline in `color-text`, never color alone. Define the focus, hover, disabled, and selected looks for every interactive element.
- **Contrast.** Text on any surface at least 4.5:1 (3:1 for large text). Marks and essential UI boundaries against their background at least 3:1. Labels on dark fills are light, and vice versa. Annotation text is one shade darker than its mark's color. Gridlines, zero lines, and borders are furniture: don't use them to carry meaning.
- **Custom values get the same checks.** Check every generated or mapped color against the contrast targets in each theme the app ships. Adjust a value that fails (darken the text, shift the accent), and tell the user which one and why, instead of shipping their value as given.
- **Known weak spots in the `tableau` preset:** `series-2` (orange) and `series-6` (yellow) fall short on white. Label those marks directly or outline them, instead of relying on the fill.
- **Reduced motion.** Use motion tokens only inside `@media (prefers-reduced-motion: no-preference)`.

## Type hierarchy

Type works in three layers, and every app uses all three:

| Layer | Owns | Where |
|---|---|---|
| Roles and cadence | What each text role is for, and how tiers differ from each other | This section |
| Scale | Each role's size, and its weight, case, and tracking where the template treats it; the number of tiers, the largest size and the floor | The template's Typography section; the default scale below when it has none |
| Chart text | Which role each chart element uses | [chart-design.md](chart-design.md), Chart text |

**Role variables carry the scale.** The root of the app's content (the root the template's Typography section names, else `#app`) sets one CSS variable per role: `--type-display`, `--type-title`, `--type-dek`, `--type-heading`, `--type-body`, `--type-label`, `--type-eyebrow`, `--type-meta`, and `--type-floor`. Page CSS and chart code both read sizes from these, so a chart lands on the same ladder as the text around it, inside any template. They are container variables, not tokens: they are set by template or app CSS, not by `design-tokens.css`.

### Roles

| Role | Job | Family | Color | Leading |
|---|---|---|---|---|
| Display | The one big statement or figure: a title slide, a KPI value | `font-story` for words, `font-display` for numbers | `color-text` | 1.0–1.1, tracking about −0.015em |
| Title | The page, slide, or story title: the answer or the question | `font-text` on a dashboard, `font-story` on a slide or story | `color-text` | 1.1–1.2 |
| Dek | One line of scope or context under the title | `font-text` | `color-text-muted` | 1.3 |
| Heading | Panel, chart, and piece titles | `font-title` on a dashboard; `font-label` where the heading must stand out from body text | `color-text` | 1.2 |
| Body | Paragraphs, bullets, annotations, help tooltips on controls (a chart tooltip follows [chart-design.md](chart-design.md)) | `font-text` | `color-text` | 1.4–1.5 |
| Label | Chart category and value labels, legends, control titles | `font-text`; the focal label in `font-label` | `color-text`; the focal label in `color-accent` | 1.2 |
| Eyebrow | A short section label above a title (optional) | `font-label`, uppercase, tracking +0.06 to +0.08em | `color-accent` | 1.2 |
| Meta | Axis ticks, units, source and as-of line, captions | `font-text` | `color-text-muted` | 1.3 |

### Cadence rules

- **Adjacent tiers differ in at least two of size, family (weight), and color.** A dek is smaller and muted; a heading is a heavier family than body text; meta is smaller and muted.
- **One ratio between steps**, about 1.25–1.33. Irregular jumps read as mistakes.
- **Four or five tiers on a surface at most.** Needing more means the surface is doing two jobs.
- **A three-step color ladder:** `color-text` for what is read first, `color-text-muted` for secondary text, `color-accent` only for the eyebrow and the focal label. Never a fourth grey.
- **Provenance and meta sit at the smallest tier**, never at the label or body size.
- **The floor is a rendered size.** No text renders below about 11px on screen. A scaled canvas sets its floor in its own units (a deck's is 20 canvas px).
- **Over budget, cut or split.** When text doesn't fit, shorten it or move it to another slide, step, or panel. Don't shrink it below its tier.
- **Weight comes from the family.** Each Tableau family loads at one weight, so a heavier tier switches family (`font-label` is Tableau Medium) and keeps `font-weight` at `weight-regular`. The `weight-*` tokens are for the fallback font.

### Default scale

For templates with no Typography section (and for `none`), set the role variables on `#app` from the tokens:

| Role | Value |
|---|---|
| `--type-display` | `var(--da-text-display)` |
| `--type-title` | `var(--da-text-title)` |
| `--type-heading` | `var(--da-text-heading)` |
| `--type-dek`, `--type-body`, `--type-label` | `var(--da-text-body)` |
| `--type-eyebrow`, `--type-meta` | `var(--da-text-caption)` |
| `--type-floor` | `11px` |

The `tableau` preset's small sizes sit close together (`text-caption` 12px, `text-body` 13.3px), as in Tableau's own worksheets. At those sizes, separate the tiers by family and color rather than size: a dek and meta are muted, a label for the focal mark is `font-label` in the accent.

### Template scale

A template's Typography section sets its own scale. Its sizes win; the roles and cadence rules above still apply. It states:

- the size of each role (or which roles it doesn't use);
- the maximum number of tiers on one surface;
- the largest size and the floor;
- a density budget for text, when the surface doesn't scroll (a deck, a fixed panel).

A chart inside a template keeps the chart rules ([chart-design.md](chart-design.md)) and takes its sizes from the template's role variables, so it matches the surface around it.

### Fonts

**Name them, don't bundle or link them.** Extensions API v1.9 and later loads the Tableau families (`"Tableau Book"`, `"Tableau Light"`, `"Tableau Regular"`, `"Tableau Medium"`, `"Tableau Semibold"`, `"Tableau Bold"`, each at normal weight) and `"Benton Sans"` (Light `100`, Book `400`, Medium `700`, Book italic) during `initializeAsync()`. Name them in CSS and they render inside Tableau. Until initialization finishes, and outside Tableau, `font-fallback` shows, so the layout must hold in either case; re-measure text-sized chart parts after `document.fonts.ready`. Never copy these font files into the package: Tableau is a licensed user of them, and they are not redistributable. Don't `<link>` a font CDN either: a remote font needs an allowlisted origin (see [external-apis.md](../4-build/external-apis.md)). For any other font, bundle it only if the user confirms it may be redistributed.

Benton Sans is Tableau's UI font. A shell uses it so it feels native to Tableau (menus, nav, panels), mostly Book; Medium for section titles; Light rarely. Content, chart tooltips included, uses the `font-*` families from the tokens, not the shell's font.

## Number formats

Use `Intl.NumberFormat` and `Intl.DateTimeFormat` with the viewer's locale. Abbreviate large values (1.2M) only in KPI tiles. Always label units and the period.

## Branding

Use brand colors for identity and emphasis, not automatically for status. Keep accessibility even when brand colors need tints, darker variants, outlines, or non-color cues. Include a logo only if the user asks for one or supplies it.
