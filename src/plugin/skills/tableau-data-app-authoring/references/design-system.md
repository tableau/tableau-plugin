# Data app design system

Named tokens for every data app template: color, type, space, shape, motion, and chart furniture. Templates decide layout. This file decides how it looks and how to wire it into the app. Specs reference tokens by name. Chart code and CSS read those names at render time, so a theme change reaches every view.

The Tableau tokens are Tableau's Smooth theme, with a dark variant from Tableau's forced-viz dark theme. The user picks the look in [design-flow.md](design-flow.md), Step 2: the Tableau tokens (light, dark, or both), their own file, or a description in words. Whichever they pick, the result is **one CSS file with these names, kept in the package at `content/src/design-tokens.css`**. That file is the only place token values live, and the app reads the look from it. Record the choice as `Design system:`, `Tokens source:`, and `Theme:` in `Resources/.agents/design.md`.

The Tableau values live in `resources/design-tokens.css` (relative to this skill directory, `$SKILL_DIR`). The Tableau theme covers surfaces, text, the accent, and chart furniture. Status colors, the neutral mark, series, ramps, space, radius, motion, shadows, and the border are extension tokens, tagged `[EXT]` in the CSS. When the look is the Tableau tokens, say once to the user that those are provisional ("the Tableau theme covers text, chart furniture and the accent; spacing and status colors are provisional") and don't present them as final.

This works with [Visual system and accessibility](visual-system.md) and [design-data-app.md](design-data-app.md). For data apps, prefer these tokens over the hex suggestions in those files. Status still needs a non-color cue.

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

Use the family for the role: panel and chart titles in `font-title` at `text-heading` and `weight-light`, slide and dashboard titles at `text-title` (slides in `font-story`), legend, filter and control titles in `font-label`, everything else in `font-text`.

## Wire it in

Skip this when `Design system:` is `none`.

1. Build `Packages/<package id>/content/src/design-tokens.css` from the user's choice. Every source ends in this file, with every name in the contract, since templates depend on them.
   - **`tableau`** (`Design system: tableau-default`): copy `resources/design-tokens.css` verbatim. Don't edit values to taste.
   - **`described`** (`Design system: custom`): copy it, then change the *values* to the look the user described. Say which values now differ from the Tableau default.
   - **`file`** (`Design system: custom`): read the user's file (CSS variables, a design-token JSON or YAML, or a brand guide) and map its values onto the contract by role: their background to `color-surface`, their body text to `color-text`, their primary or brand color to `color-accent`, their fonts to the `font-*` families, and so on. A name the file already gives as `--da-*` is used as is. A name the file doesn't cover keeps the Tableau value. If the host can't read the file, say so and ask for the values in text. Don't ship the file itself: the app loads only `design-tokens.css`. Put a one-line comment at its top naming the source file, and record in `design.md` which roles came from the file and which stayed default.
2. Light, dark, or both.
   - **Both** (`Theme: both`): leave `<html>` without a `data-theme` attribute. The tokens follow each viewer's light or dark setting, as the Tableau file does.
   - **Light** or **dark**: set `data-theme="light"` or `data-theme="dark"` on the `<html>` element in `content/index.html`, so the app is pinned to that theme.
   - For `described` and `file`, keep the file's structure: light values in `:root`, dark overrides in the two dark blocks (the media query and the `data-theme="dark"` rule). Give both themes values for the roles the dark blocks re-value (surface, panel, text, muted text, border, grid, zeroline, tooltip, skeleton). If the user gave one theme and wants both, derive the other (dark surfaces and text, the same accent) and say so. If they gave one theme and chose it alone, a derived second theme isn't needed.
3. In `content/index.html`, load it before the app's own styles:

   ```html
   <link rel="stylesheet" href="src/design-tokens.css" />
   <link rel="stylesheet" href="src/styles.css" />
   ```

   Only files under `content/` are served, so the file must live there, and it is packed into the `.twbx` with the rest of `content/`.
4. Replace the starter's `styles.css` (hard-coded colors and `system-ui`) with CSS that uses tokens only. The starter's `.error` rule should read `color: var(--da-color-bad)`.
5. Chart code can't read `var(...)` inside a chart spec or a canvas call. Read token values at render time and pass them to whatever draws the chart:

```js
function token(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

function ramp(prefix, n) {
  var out = [];
  for (var i = 1; i <= n; i++) { out.push(token('--da-' + prefix + '-' + i)); }
  return out;
}

// Library-neutral: every value a chart needs, read from tokens at render time.
function chartStyle() {
  return {
    font: token('--da-font-text'), labelSize: token('--da-text-caption'),  // rem; ×16 for px
    text: token('--da-color-text'), muted: token('--da-color-text-muted'),
    grid: token('--da-color-grid'), zeroline: token('--da-color-zeroline'),
    axis: token('--da-color-axis'), reference: token('--da-color-reference'),
    accent: token('--da-color-accent'),
    neutral: token('--da-color-neutral-mark'),   // grey by default; spend the accent deliberately
    series: ramp('series', 7), seq: ramp('seq', 5), div: ramp('div', 5)
  };
}
```

Re-run `render()` when the theme changes, since the tokens are read at render time.

**Which library.** The templates don't pick one.

- Draw simple marks (bars, lines, dots, KPI tiles, sparklines, tables) as plain SVG or DOM. They are small, load fast, and take `chartStyle()` values directly.
- Bring in a charting library only for what is impractical by hand. Vendor it locally (no CDN) and keep it small: a large bundle can slow or break live loading, so confirm the published app loads.
- If the user or the app's recorded settings name a library, use that one. The scaffold's starter suggests Vega-Lite as its default.
- Whatever draws the chart reads `chartStyle()`, never raw colors. For Vega-Lite the map is `axis.gridColor` ← `grid`; `axis.domainColor` and `tickColor` ← `axis`; `axis.labelColor` and `legend.labelColor` ← `muted`; `axis.titleColor` and `legend.titleColor` ← `text`; `mark.color` ← `neutral`; `range.category` ← `series`; `range.ramp` ← `seq`; `range.diverging` ← `div`; `font` ← `font`; and `background` and `view.stroke` null, since the panel behind the chart supplies the surface.

## Rules

- **Tokens by name, never raw colors** in app or template CSS or JS (except inside `design-tokens.css`). A raw color can't be re-themed, and it breaks dark mode.
- **Only listed tokens.** A name you guess silently resolves to nothing, so the property is dropped with no error. If a role is missing, say so instead of inventing a name.
- **Grey plus one accent.** Default marks to `color-neutral-mark`. Spend `color-accent` on the mark that carries the insight. Use `series-*` only when distinct categories are the point, and `seq-*` or `div-*` for ordered or two-sided magnitude. Never use hue for ordered data.
- **Status is never color alone.** Pair `good` / `warn` / `bad` with a word, a sign, or an icon.
- **Selection.** The Tableau theme defines no selected or hover look a viewer can format. Mark a selection with `color-accent` against `color-neutral-mark` plus an outline in `color-text`, never color alone.
- **Fonts: name them, don't link them.** The Tableau families in `font-*` resolve where the viewer has them installed and fall back to `font-fallback` otherwise, so the layout must hold in either. Don't `<link>` a font CDN: a remote font needs an allowlisted origin (see [external-apis.md](external-apis.md)). Don't copy Tableau's font files into the package unless the user confirms they may be redistributed.
- **Contrast.** Text on any surface at least 4.5:1 (3:1 for large text), marks against their background at least 3:1. With the default values, text and the accent pass in both themes. `series-2` (orange) and `series-6` (yellow) fall short on white: label those marks directly or outline them instead of relying on the fill. Gridlines, zero lines, and the dark border are furniture, not data. Don't use them to carry meaning.
- **Custom values get the same checks.** Check generated or mapped colors against the contrast targets above, in each theme the app ships. Adjust a value that fails (darken text, shift the accent) and tell the user which one and why, instead of shipping their value as given.
- **Reduced motion.** Use motion tokens only inside `@media (prefers-reduced-motion: no-preference)`.

## States

Every region that loads data needs all three, built from tokens:

- **Loading.** A skeleton block in `color-skeleton` the size of the content, so the layout doesn't jump.
- **Empty.** A short sentence in `color-text-muted` saying why there is nothing (no rows for these filters, not "no data"), with the way back (reset filters).
- **Error.** The starter's `renderError`, styled with `color-bad`. Show the message and what the user can do. An error replaces the whole app, since `renderError` clears `#app`.

Number formats: use `Intl.NumberFormat` and `Intl.DateTimeFormat` with the viewer's locale, abbreviate large values (1.2M) only in KPI tiles, and label units.
