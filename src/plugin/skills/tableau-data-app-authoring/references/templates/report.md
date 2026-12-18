# Report template

Storytelling. Vehicle: a page read top to bottom, with charts beside text, reasoning, and caveats. The insight, the narrative, and the evidence are the same as in other storytelling templates. This file only changes the vehicle.

## Purpose

- **Goal.** Explain findings so a reader can follow the reasoning and the limits.
- **Task.** Document what was analyzed, what was found, and what the data cannot say.
- **Audience.** Readers who need evidence and caveats, not only the answer.
- **Seen as.** Read alone. Light interaction: scroll and jump to sections.
- **Aliases.** Report, write-up, long-form, memo, "document the analysis", "evidence", "with methodology", "findings and caveats".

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
