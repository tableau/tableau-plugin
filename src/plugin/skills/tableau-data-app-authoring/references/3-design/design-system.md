# Design system

The frame every data app's look is built in: how style decisions are layered, which tokens the shared code needs, and the few things every look must and must not do. It doesn't define a look. The look lives in the app's token library, chosen from a preset, a user's file, or a look designed for the app ([custom-design-system.md](custom-design-system.md)). Phase 3, Step 5 uses this file to build `design-tokens.css` and to apply color and type to the views. Phase 4 wires the file into the app ([author-app.md](../4-build/author-app.md), Wire the tokens).

Templates decide layout. The token library decides how it looks. Specs and code reference tokens by name, and chart code reads them at render time, so a theme change reaches every view.

Whatever the source, the result is **one CSS file**: `$WORK/design/design-tokens.css` in Phase 3, then `content/src/design-tokens.css` in the package. It is the only place token values live.

## Style layers

An app has two kinds of parts, and three layers decide how they look.

- **Content** is everything the app draws for the spec: titles and text, KPI figures, charts and everything that belongs to a chart (its labels, legend, annotations, and its **chart tooltip**, the tooltip of a data mark), controls, and the loading, empty, and error states. Content is styled by layers 1 and 2.
- **The shell** is a ready-made frame a template ships around the content, with its own HTML, CSS, and JS in the template's `resources/`. To find out whether a template has one, look for a `## Shell` section in its template.md: that section names the shell's files, how to wire them, and which parts are content. With no such section, there is no shell and layer 3 doesn't apply. The shell is layer 3.

| Layer | What | Decides | Applies to |
|---|---|---|---|---|
| **1. Style** (final say) | The app's `design-tokens.css`, the rules in this file, and [chart-design.md](chart-design.md) | Families, colors, surfaces, borders, depth, radii, spacing, motion; how each chart element and the chart tooltip use them | All content |
| **2. Template** | The template's Typography section and any content CSS it ships in `resources/` (its `## Shell` section says which files are content) | The type scale (which roles it uses, each role's size, weight, case, and tracking; the largest size, the floor; the density budget) and the layout. Never a family, color, border, or shadow | The content of an app on that template |
| **3. Shell** | The template's shell files, as shipped | Its own look (its interface font, sizes, and the knobs its `## Shell` section lists) and behavior | Only the shell |

How they combine:

- **Layer 1 has the final say.** Everything in the app's own CSS (`styles.css` and the chart code) uses its tokens and roles. Layer 2 sets the roles' sizes and treatments, and the layout, and nothing else: it never picks a family, color, border, or shadow; those come from the tokens. When a template treats a role (uppercase eyebrows, say), every element in that role gets it, chart text included. When layer 2 is silent, the default scale below applies.
- **The user's explicit request wins over every layer.** A size, color, or treatment the user asked for is kept, and recorded in DESIGN.md.
- **The shell is used as shipped.** Copy its files and don't restyle them, unless the user explicitly asks for a change to the shell (or the template lists a knob for it). It is not content: the content rules and the content checks in [verify-app.md](../4-build/verify-app.md) don't apply to it. Don't restyle it to match the content, and don't style content to match it.
- **Content never inherits from the shell.** Content that has to sit in the shell's DOM, such as a chart tooltip placed outside a scaled stage, sets its own family, sizes, and colors from layers 1 and 2. Otherwise it picks up the shell's interface font and reads as part of the frame.
- **Other tooltips are not chart tooltips.** A help tooltip on a content control is content (layer 1). A tooltip on a shell button is shell.

## Tokens

Every name has the prefix `--da-`. The names are a vocabulary, not a style: they say what a value is *for*, and the look decides the value. Several names may share one value (one family for every role, `0` for both radii), and a look may add names of its own.

### Core: every token file defines these

Templates, chart code, and the preview checks read these names, so each one must resolve.

| Group | Tokens | Role |
|---|---|---|
| Surfaces and text | `color-surface`, `color-panel`, `color-text`, `color-text-muted`, `color-border` | Page; panels, slides, and floating surfaces such as tooltips; primary text; secondary text; dividing lines and outlines |
| Marks | `color-accent`, `color-neutral-mark` | The one highlight hue; the grey for every non-focal mark |
| Status | `color-good`, `color-warn`, `color-bad` | Fills for status marks; always paired with a label or icon |
| Chart furniture | `color-grid`, `color-zeroline`, `color-axis`, `color-reference` | Gridlines (also the fill of loading placeholders), the zero line, axis lines, target and benchmark lines |
| Categorical | `series-1` … `series-7` | Distinct hues in a fixed order; at most seven, group the rest as "Other" |
| Sequential | `seq-1` … `seq-5` | One-direction magnitude, light to dark |
| Diverging | `div-1` … `div-5` | Two directions from a meaningful center; `div-3` is the neutral midpoint |
| Type | `font-fallback`, `font-text`, `font-title`, `font-story`, `font-label`, `font-display`; `text-caption`, `text-body`, `text-heading`, `text-title`, `text-display`; `weight-light`, `weight-regular`, `weight-medium`, `weight-bold`; `leading-tight`, `leading-normal` | Families by role (body and labels, panel titles, page and slide titles, emphasis, big figures), a size ladder, weights, line heights |
| Space and shape | `space-xs` … `space-xl`, `radius-sm`, `radius-md` | The spacing scale; small and large corner radii |
| Motion | `dur-fast`, `dur-base`, `dur-slow`, `ease-out` | Durations and easing |

### Optional: define them when the look uses them

| Group | Tokens | Role |
|---|---|---|
| Elevation | `shadow-raised`, `shadow-floating` | A resting container that lifts off the page; a floating surface (chart tooltip, menu, popover, dialog). A flat look leaves them out. |
| The look's own | Any `--da-` name the look needs: gradient stops, a texture, a third radius, a rule weight, a second display family | Defined in `design-tokens.css` and listed in DESIGN.md `## Look` |

Code that reads an optional token always gives a fallback, so a look without it still renders: `box-shadow: var(--da-shadow-floating, none)`.

### Themes

Light values live in `:root`. Dark overrides live in two blocks: the `prefers-color-scheme: dark` media query and the `[data-theme="dark"]` rule. Both re-value every color the dark theme changes: at least surface, panel, text, muted text, border, grid, and zeroline, plus any optional token that is a color or a shadow.

## Deriving values

Phase 2 recorded the source ([design-tokens/routing.md](../2-discover/design-tokens/routing.md)):

- **`preset`:** copy the library's `tokens.css` verbatim ([design-tokens/routing.md](../2-discover/design-tokens/routing.md), The token libraries). Don't edit values to taste. Read its `library.md`: mention its provisional values once, and apply its known weak spots to the views.
- **`described`:** design the look first, as [custom-design-system.md](custom-design-system.md) says, then build the library: start from a copy of the default preset so every core name exists, change the values to the look, and add the optional tokens it uses. Say which values now differ from the default.
- **`file`:** read the user's file (CSS variables, a design-token JSON or YAML, or a brand guide) and map its values onto the core **by role**: their background to `color-surface`, their body text to `color-text`, their primary or brand color to `color-accent`, their fonts to the `font-*` families, their shadows to the elevation tokens, and so on. A name the file already gives as `--da-*` is used as is. A core role the file doesn't cover keeps the default preset's value. Put a one-line comment at the top naming the source file, and record in DESIGN.md which roles came from the file and which stayed default. Don't ship the user's file itself: the app loads only `design-tokens.css`.
- **One theme given, both wanted:** derive the other (dark surfaces and text, the same accent) and say so. One theme given and chosen alone: no derived theme is needed.

## Must do

These hold for every look, because they decide whether the data can be read and used.

- **Use tokens by name.** App and template CSS and JS use `var(--da-…)`, never raw colors or one-off lengths (except inside `design-tokens.css`). A raw value can't be re-themed and breaks dark mode. Spacing, radii, and shadows come from the tokens too, so the rhythm stays consistent.
- **Define every token you read.** A name that isn't in `design-tokens.css` resolves to nothing, and the property is silently dropped. Add the name to the file, or read it with a fallback if it is optional.
- **Grey plus one accent.** Default marks to `color-neutral-mark`, and spend `color-accent` on the mark that carries the insight. One accent bar among eleven grey ones communicates the ranking at a glance; twelve colors communicate nothing. Use one attribute for the pop-out: color *and* shape together forces a slow search.
- **Match the palette type to the data.** `series-*` only when distinct categories are the point; `seq-*` for one-direction magnitude; `div-*` for two directions from a meaningful center, with the midpoint pinned to the real center (zero for profit, not the data average).
- **Choose status by the favorable direction.** An increase may be unfavorable (cost, incidents, latency). Pick `good` and `bad` by what is good for this metric, not by the sign.
- **Keep categories consistent.** A category keeps its color in every view. Assign colors by value, not sort order. "Other" and baselines are grey.
- **Meet contrast in every theme.** Text at least 4.5:1 against what is behind it (3:1 for large text, about 24px, or 19px bold). Marks, focus indicators, and essential UI boundaries at least 3:1. Check every value the app ships (a preset, a generated look, or a user's file), and adjust one that fails, telling the user which one and why.
- **Design every state.** Every interactive element has hover, `:focus-visible`, selected, and disabled looks, and a visible focus indicator. A selection is marked by more than color (an outline in `color-text`, a weight change). The loading, empty, and error states are designed, not left blank ([layout-and-interaction.md](layout-and-interaction.md)).
- **Make targets usable.** Controls and focusable marks have a hit area of at least 24×24 CSS px.
- **Respect reduced motion.** Use the motion tokens only inside `@media (prefers-reduced-motion: no-preference)`.

## Must not do

- **Never encode meaning by color alone.** Pair `good`, `warn`, and `bad` with a word, a sign, or an icon; never red versus green alone.
- **Never use hue for ordered data.** Ordered values get a sequential or diverging ramp.
- **Never put meaning in furniture.** Gridlines, zero lines, and borders support reading; they don't carry data.
- **Never let decoration cost the data.** No texture, gradient, or effect under the marks of a chart or behind text that drops contrast below the targets. No motion that delays reading a value, and no looping animation.
- **Never shrink text to make it fit.** Shorten it, or move it to another panel, step, or slide (Type hierarchy, below).

## Type hierarchy

Hierarchy is contrast between layers of text. Each layer should look clearly different from its neighbors, using **size**, **weight**, and **tone** (`color-text`, `color-text-muted`, or a deliberate tint or shade of the text color). Use `color-accent` on text deliberately, for the one thing that should be read first. Which layers an app needs, and how they look, depend on its content, its template, and its look.

Type works in three layers:

| Layer | Owns | Where |
|---|---|---|
| Roles | What each kind of text is for | This section |
| Scale | Which roles a surface uses, each role's size and treatment, the largest size and the floor | The template's Typography section; the default scale below when it has none |
| Chart text | Which role each chart element uses | [chart-design.md](chart-design.md), Text on the chart |

**Role variables carry the scale.** The root of the app's content (the root the template's Typography section names, else `#app`) sets one CSS variable per role, and page CSS and chart code both read sizes from them, so a chart lands on the same scale as the text around it. They are container variables set by template or app CSS, not tokens.

| Role | Variable | Job | Family token | Required |
|---|---|---|---|---|
| Title | `--type-title` | The page, slide, or story title: the answer or the question | `font-story` | Yes |
| Heading | `--type-heading` | Panel, chart, and piece titles | `font-title` | Yes |
| Body | `--type-body` | Paragraphs, bullets, annotations | `font-text` | Yes |
| Label | `--type-label` | Chart category and value labels, legends, control titles | `font-text`; `font-label` for the focal label | Yes |
| Meta | `--type-meta` | Axis ticks, units, source and as-of line, captions | `font-text` | Yes |
| Floor | `--type-floor` | The smallest size anything may render at | | Yes |
| Display | `--type-display` | One big statement or figure | `font-display` | Only if the content has one |
| Others | `--type-dek`, `--type-eyebrow`, or a template's own | A line of context under a title, a section label, and so on | The template's choice | Only if the template or look uses them |

Each role takes its family from its family token, so the look changes a role's voice by changing the token's value (several tokens may name one family). Tone is `color-text` for what is read first and `color-text-muted` for what supports it. Chart code reads only the required roles, so it works in any template.

### Must do

- **Make adjacent layers clearly distinct.** Two layers that sit next to each other differ in at least two of size, weight, and tone. When size alone separates them, keep a steady ratio of at least about 1.2 between steps.
- **Keep the scale small.** Few layers on one surface (the template sets a maximum). Needing more means the surface is doing two jobs.
- **Respect the floor.** No text renders below about 11px on screen. A scaled canvas sets its floor in its own units (a deck's is 20 canvas px).
- **Set leading and measure for reading.** Large display text is tight (about 1.0–1.2); body text is open (about 1.4–1.6). Paragraphs run about 45–75 characters per line.
- **Use tabular figures** (`font-variant-numeric: tabular-nums`) for numbers that align or update.
- **Over budget, cut or split.** When text doesn't fit, shorten it or move it to another panel, step, or slide. Don't shrink it below its role.
- **Take weight from the family with the Tableau fonts.** Each Tableau family loads at one weight, so a heavier layer switches family (Tableau Medium, say) and keeps `font-weight` at `weight-regular`. The `weight-*` tokens are for the fallback and for fonts that load several weights.

### Default scale

For templates with no Typography section (and for `none`), set the role variables on `#app` from the tokens:

| Role | Value |
|---|---|
| `--type-display` (if used) | `var(--da-text-display)` |
| `--type-title` | `var(--da-text-title)` |
| `--type-heading` | `var(--da-text-heading)` |
| `--type-body`, `--type-label` | `var(--da-text-body)` |
| `--type-meta` | `var(--da-text-caption)` |
| `--type-floor` | `11px` |

When small sizes sit close together (the `tableau` preset's caption and body are 12px and 13.3px, as in Tableau's own worksheets), separate those layers by weight and tone rather than size.

### Template scale

A template's Typography section sets its own scale. Its sizes win; the roles and the rules above still apply. It states which roles it uses and the size of each, the maximum number of layers on one surface, the largest size and the floor, and a density budget for text when the surface doesn't scroll (a deck, a fixed panel).

A chart inside a template keeps the chart rules ([chart-design.md](chart-design.md)) and takes its sizes from the template's role variables, so it matches the surface around it.

### Fonts

**Name the Tableau families; bundle any other; never link one.** Extensions API v1.9 and later loads the Tableau families (`"Tableau Book"`, `"Tableau Light"`, `"Tableau Regular"`, `"Tableau Medium"`, `"Tableau Semibold"`, `"Tableau Bold"`, each at normal weight) and `"Benton Sans"` (Light `100`, Book `400`, Medium `700`, Book italic) during `initializeAsync()`. Name them in CSS and they render inside Tableau. Until initialization finishes, and outside Tableau, `font-fallback` shows, so the layout must hold in either case; re-measure text-sized chart parts after `document.fonts.ready`. Never copy these font files into the package: Tableau is a licensed user of them, and they are not redistributable. Don't `<link>` a font CDN either: a remote font needs an allowlisted origin (see [external-apis.md](../4-build/external-apis.md)). Any other font is bundled: put its `.woff2` files and its license in the package, declare them with `@font-face`, and name the family in the `font-*` tokens. An openly licensed font (SIL Open Font License or Apache 2.0) may be bundled without asking; a commercial font only if the user confirms it may be redistributed. Bundle only the weights the type roles use.

Benton Sans is Tableau's UI font. A shell uses it so it feels native to Tableau (menus, nav, panels). Content, chart tooltips included, uses the `font-*` families from the tokens, not the shell's font.

## Number formats

Use `Intl.NumberFormat` and `Intl.DateTimeFormat` with the viewer's locale. Abbreviate large values (1.2M) only in KPI tiles. Always label units and the period.

## Branding

Use brand colors for identity and emphasis, not automatically for status. Keep accessibility even when brand colors need tints, darker variants, outlines, or non-color cues. Include a logo only if the user asks for one or supplies it.
