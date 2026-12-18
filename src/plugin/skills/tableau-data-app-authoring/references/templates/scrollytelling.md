# Scrollytelling template

Storytelling. Vehicle: scroll down and the chart changes with each step. The insight, the narrative, and the evidence are the same as in other storytelling templates. This file only changes the vehicle.

## Purpose

- **Goal.** Explain a multi-step argument to people reading alone, at their own pace.
- **Task.** Advance through beats while one view updates to prove each claim.
- **Audience.** Readers alone online who will not be walked through slides.
- **Seen as.** Read alone. Interaction is stepping: scroll or previous/next.
- **Aliases.** Scrollytelling, scrolly, "scroll through", "story that unfolds", "explain step by step to readers".

## Layout or structure

| Part | Job |
|---|---|
| Header | The answer first, as a sentence |
| Steps | 3–6 text steps, each making one claim |
| Sticky chart | The one view, which changes as the active step changes |
| Step nav | Previous and next, so the story works without scrolling |
| Provenance | Datasource name and as-of time |

## Primary interaction

Scroll sets the active step; buttons and keyboard do the same. The chart state comes from the step index, not from scroll position alone. Motion respects `prefers-reduced-motion`.

## Practices for this template

- One claim per step.
- The chart state for each step is defined up front (what is highlighted, what range).
- Text and chart stay in sync: the chart never shows a state its step does not describe.
- Confirm the headline and 3–5 beats against aggregates before handing off.
- Typical failures: animation for its own sake; text and chart out of sync.

## Tricky builds

True sticky scroll-driven chart changes are hard to guarantee inside a Tableau extension pane. Approximate with:

1. Explicit previous/next (and keyboard) that always work, even when scroll events are unavailable.
2. A step index that drives the chart state.
3. Optional scroll listeners that update the same step index when the sandbox supports them.

If the approximation is not enough, hand off to a web story outside the workbook, or offer `briefing-deck` for the same argument in steps. Say which path the spec takes.

## When to choose it

| Choose | When |
|---|---|
| This template | A multi-step argument for readers alone, and scroll pacing helps |
| `briefing-deck` instead | Presented live, or sticky scroll is not available |
| `report` instead | Readers need long reasoning and a method section |
| An exploratory template instead | Viewers need to filter or try a change |

## What stays and what responds

| Stays (author) | Responds (viewer) |
|---|---|
| Claim on each step, chart state per step, order | Which step is active |
| Insight and closing caveat | Scroll or button progress |

## Combining

Often ends in a `general-dashboard` so the reader can explore after the argument. Can convert cleanly to `briefing-deck` (each step becomes a slide). Name the join or conversion in the spec.
