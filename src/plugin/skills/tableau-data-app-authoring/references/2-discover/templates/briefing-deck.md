# Briefing deck template

Storytelling. Vehicle: slides clicked through, one message each, presented live. The insight, the narrative, and the evidence are the same as in other storytelling templates. This file only changes the vehicle.

## Purpose

- **Goal.** Persuade or reach a decision in a meeting.
- **Task.** Walk the audience through findings in a fixed order that builds to a recommendation.
- **Audience.** People in a live session who will act, or readers who want the argument in order.
- **Seen as.** Presented live. Light interaction: the author controls the order; the viewer advances.
- **Aliases.** Slide show, slides, deck, presentation, "present", briefing, "walk through", "talk track", "for the meeting".

## Layout or structure

One slide shown at a time.

| Part | Job |
|---|---|
| Stage | The current slide |
| Slide title | The slide's point, as a sentence |
| Slide visual | The one view that proves it |
| Slide takeaway | Optional "so what", filled from the data |
| Nav | Previous, next, and direct slide selection |
| Progress | Optional position in the sequence |
| Appendix | Optional drill slides after the argument, not in the main sequence |
| Provenance | Datasource name and as-of time |

The first slide states the answer (the headline). The last slide states the recommendation and what the data does not show.

## Primary interaction

Step with buttons, pagination, or arrow keys. Navigation must not depend on scrolling. Optional notes for the presenter. Filters only when a slide truly needs one; otherwise the author fixes the scope.

## Practices for this template

- One point and one chart per slide.
- Titles are sentences. Read in sequence, they tell the argument. Test by reading only the titles.
- The first slide states the answer, not the topic.
- Figures and anything that turns on a number come from the data, not typed in.
- Confirm the headline and 3–5 beats against aggregates before handing off. Drop or rewrite a claim the data does not support.
- Typical failures: slides that are data dumps; titles that name a topic so the sequence does not read as a story.

## Tricky builds

A coded data app stages one slide at a time from a sequence of slide definitions. Native Tableau Story points can approximate the vehicle when a data app is not required. Keep queries per slide when the deck is large; do not load every slide's data up front unless the deck is small.

## When to choose it

| Choose | When |
|---|---|
| This template | Someone will present it live to get a decision |
| `report` instead | Readers need reasoning and caveats on their own |
| `scrollytelling` instead | Readers alone, and scroll-stepped pacing fits better |
| `general-dashboard` or `what-if` instead | Viewers need to explore or try a change themselves |

## What stays and what responds

| Stays (author) | Responds (viewer) |
|---|---|
| Message on each slide, order of slides, which chart proves each beat | Which slide is showing |
| Insight and recommendation | Optional slide-level filters, if any |

## Combining

Often ends in a `general-dashboard` or `what-if` so the audience can ask their own questions or try the recommendation (`Ends in explorer: yes` or a what-if join). The last slide hands off filters, selection, or lever starting points. Say what the viewer meets where they join.
