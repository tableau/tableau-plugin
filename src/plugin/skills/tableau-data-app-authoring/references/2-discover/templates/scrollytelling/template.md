---
name: scrollytelling
label: Scrollytelling
description: >-
  A story read at the reader's own pace: as they scroll or step through 3–6
  short text steps, one sticky chart changes to prove each claim. Made for
  readers alone who won't be walked through slides. The author drives.
category: storytelling
drives: author
seen_as: [read-alone]
signals:
  strong: [explain, engage, headline-and-beats]
  against: [react-now, look-up-items, try-a-change, reach-a-target, many-fields-no-headline]
variants: {}
aliases: [scrollytelling, scrolly, "scroll through", "story that unfolds", "explain step by step to readers"]
data_gate: A headline finding with 3–6 beats that one chart can show in turn.
fallback: Suggest briefing-deck.
inputs: [headline, beats, limits, chart-state-per-step]
combines_with: [general-dashboard, briefing-deck]
build_cost: 5
---

# Scrollytelling

Scroll down and the chart changes with each step. The insight, the narrative, and the evidence work as in the other storytelling templates. This file only sets the vehicle.

## Inputs to confirm

Run [confirm-story.md](../confirm-story.md) in Phase 2b: the headline, 3–6 beats (each beat becomes a step), and what the data doesn't show (the closing step). For each beat, also draft the chart state it needs (what is highlighted, what range), so the user confirms the steps against one shared chart.

## Purpose

- **Goal.** Explain a multi-step argument to people reading alone, at their own pace.
- **Task.** Advance through beats while one view updates to prove each claim.
- **Audience.** Readers alone online who won't be walked through slides.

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

## Spec sections

Add a `## Steps` section to `DESIGN.md`: for each step, the beat it carries and the chart state it needs (what is highlighted, what range), all on the one shared chart.

**Checks** ([verify-spec.md](../../../3-design/verify-spec.md)):

- [ ] 3–6 steps, one per beat, each with a defined chart state.
- [ ] Every chart state is one the shared chart can show.

## Practices for this template

- One claim per step.
- The chart state for each step is defined up front (what is highlighted, what range).
- Text and chart stay in sync: the chart never shows a state its step does not describe.
- Confirm the headline and 3–6 beats against aggregates before handing off.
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
