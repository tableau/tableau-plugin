# Visual system and accessibility

> Adapted from the Tableau visualization advisor.

For data apps, prefer the named tokens in [Design system](3-design/design-system.md) and [`design-tokens/tableau.css`](2-discover/design-tokens/tableau.css) over the hex suggestions below. Status still needs a non-color cue.

## Color

Define roles before hex values:

- primary/highlight;
- neutral/context;
- categorical series where needed;
- favorable, unfavorable, and warning states;
- background, text, gridlines, and focus/selection states.

Semantic direction depends on the metric: an increase may be unfavorable for cost, incidents, or latency. Pair status color with text, icon, shape, position, or pattern. Keep category assignments consistent across views.

### Starting palette (suggestions, not guarantees)

- **Status:** encode with color + shape + text together. Default to blue `#4E79A7` (good/on track, circle or check), orange `#F28E2B` (alert, triangle), gray `#9C9C9C` (neutral, square or dash). Avoid red/green pairs as the default; use them only if the user asks.
- **Categorical:** at most 7 colors, assigned by value (not sort order), most important category gets the most prominent color, "Other" and baselines in gray. Starting order: `#4E79A7`, `#F28E2B`, `#59A14F`, `#E15759`, `#EDC948`, `#B07AA1`, `#76B7B2`.
- **Context vs focus:** neutral gray for context, one accent for the focus.

Do not claim accessibility from a palette list. State intended foreground/background pairs and verify contrast in the rendered implementation. As design targets, use at least 4.5:1 for normal text, 3:1 for large text, and 3:1 for essential graphical objects and UI boundaries where the applicable standard requires it. Account for focus, hover, disabled, and selected states.

## Typography and labels

For data apps, the roles, the cadence between tiers, and the scale are in [Design system](3-design/design-system.md) (Type hierarchy), and chart text roles are in [Chart design](3-design/chart-design.md). Avoid naming a font that is not known to be installed or permitted.

Use plain-language display names, units, period context, and consistent number formats. Prefer direct labels when practical. Never put required information only in a tooltip.

## Branding

Use brand colors for identity and emphasis, not automatically for semantic status. Preserve accessibility even when brand colors require tints, darker variants, outlines, or non-color cues. Include logo placement only if the user requests or supplies branding.
