---
name: report
label: Report
description: >-
  A page read top to bottom: the answer first, then one section per finding
  with prose beside the chart that supports it, and a method section with the
  caveats. Made for readers on their own who need the reasoning and limits, not
  only the answer. The author drives.
category: storytelling
drives: author
seen_as: [read-alone]
signals:
  strong: [document-evidence, explain, headline-and-beats]
  partial: [decide-in-a-meeting]
  against: [react-now, look-up-items, try-a-change, reach-a-target, many-fields-no-headline]
variants: {}
aliases: [report, write-up, long-form, memo, "document the analysis", evidence, "with methodology", "findings and caveats"]
data_gate: At least two dimensions or two measures, enough for several analyses.
fallback: Suggest briefing-deck if a live walk-through fits.
inputs: [headline, beats, limits]
combines_with: [general-dashboard, what-if]
build_cost: 4
---

# Report

A page read top to bottom, with charts beside text, reasoning, and caveats. The insight, the narrative, and the evidence work as in the other storytelling templates. This file only sets the vehicle.

## Inputs to confirm

Run [confirm-story.md](../confirm-story.md) in Phase 2b: the headline (the summary in the header), 3–5 beats (each beat becomes a section), and what the data doesn't show (the method section).

## Purpose

- **Goal.** Explain findings so a reader can follow the reasoning and the limits.
- **Task.** Document what was analyzed, what was found, and what the data can't say.
- **Audience.** Readers who need evidence and caveats, not only the answer.

## Layout or structure

| Part | Job |
|---|---|
| Header | Title, the answer first as a short summary, and the scope |
| Contents | Optional list of links when there are more than three sections |
| Section | One per beat: heading that states the claim, prose, and the figure that supports it |
| Method | What was analyzed, with which fields and filters, caveats, and what the data does not show |
| Provenance | Datasource name and as-of time |

Each section gets its own id. A figure sits beside or directly under the paragraph that cites it.

## Primary interaction

Scroll and in-page links. Filters, if any, are fixed to the values the method states. The reader does not reshape the analysis.

## Practices for this template

- The header gives the answer first.
- Every figure is cited in the prose, and every claim in the prose points to a figure.
- A heading states the claim, not the topic.
- Caveats are stated in method, plainly: what was not measured, what was assumed.
- Numbers in the prose come from the data, not typed in.
- Confirm the headline and 3–5 beats against aggregates before handing off.
- Typical failures: figures never mentioned in the text; a wall of text with no view.

## Tricky builds

A coded data app can keep sections as data (an array of section definitions) and one query per figure. A native workbook can approximate a report with a scrolling dashboard and text objects; say so when that is enough. Headings must form a real outline for assistive tech.

## When to choose it

| Choose | When |
|---|---|
| This template | People need the reasoning and caveats, not just the answer |
| `briefing-deck` instead | The same argument will be presented live |
| `scrollytelling` instead | The same argument should step a sticky chart as the reader scrolls |
| An exploratory template instead | The reader needs to filter or try a change |

## What stays and what responds

| Stays (author) | Responds (viewer) |
|---|---|
| Claims, order of sections, which figure supports each claim | Scroll position and which section link was followed |
| Method, caveats, fixed filters | Nothing that changes the analysis |

## Combining

Often ends in a `general-dashboard` so a reader can check a finding against the data. Carry the filters the method stated. Can precede a `what-if` when the recommendation is something to try. Name the join in the spec.
