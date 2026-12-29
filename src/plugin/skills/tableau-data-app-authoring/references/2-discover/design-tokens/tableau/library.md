---
name: tableau
label: Tableau Smooth
description: >-
  The classic Tableau look with white or near-black surfaces, the Tableau 10
  palette, flat containers, and the Tableau fonts, so the app feels native next
  to Tableau's own views.
themes: [light, dark, both]
order: 1
aliases: [Tableau look, Tableau tokens, default, Smooth, native]
---

# Tableau

The look of Tableau's own worksheets and dashboards. Surfaces, text, the accent, and chart furniture come from Tableau's Smooth theme. The categorical palette is Tableau 10. Containers are flat and set apart by a border. The fonts are the Tableau families, which the Extensions API loads inside Tableau.

Choose it when the app should sit next to Tableau views without standing out, or when the user has no look in mind.

## Where the values come from

Each line of [tokens.css](tokens.css) ends with a tag:

- `[SMOOTH]`: Tableau's default light theme, only the elements a user can format.
- `[DARK]`: Tableau's forced dark theme, filtered to those same elements.
- `[EXT]`: not defined by either theme. A data app needs it, so it's an interim value. Search for `TODO(user)`.

## Provisional values

The `[EXT]` values (status colors, space, ramps, motion, and the border) are provisional. When this library is chosen, say so once, and don't present them as final.

## Known weak spots

Three Tableau 10 colors fall short of the 3:1 contrast that marks need against the white surface:

| Token | Value | On white |
|---|---|---|
| `series-2`, and `color-warn` (same orange) | `#f28e2b` | about 2.4:1 |
| `series-4` (teal) | `#76b7b2` | about 2.3:1 |
| `series-6` (yellow) | `#edc948` | about 1.6:1 |

They are kept as Tableau ships them, so the app matches Tableau's own views. Work around them in the views:

- **With few categories, use the ones that pass.** `series-1`, `series-3`, `series-5`, and `series-7` all reach 3:1 on white, so three or four categories can skip the weak ones. Keep each category's color the same across views.
- **When a weak color is used, don't rely on its fill alone.** Label those marks directly, or give them a 1px outline in `color-text-muted`. Don't use a weak color for thin lines, small dots, or text.
- **Status `warn` always has its word or icon**, as every status color does.

The series and ramp colors are shared by both themes and haven't been checked against the dark surface (`TODO(user)`).

## Fonts

The `font-*` tokens name the Tableau families (Tableau Book, Light, Regular, Medium), which the Extensions API loads during `initializeAsync()`. They are never bundled. Outside Tableau, the system fallback stack shows ([design-system.md](../../../3-design/design-system.md), Fonts).
