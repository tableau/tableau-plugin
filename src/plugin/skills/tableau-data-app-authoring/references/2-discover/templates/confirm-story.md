# Confirm the story (storytelling templates)

The inputs to confirm for every storytelling template (Phase 2b); each one's `## Inputs to confirm` points here and adds what differs. A storytelling app is only as good as the finding it tells. Before designing, write down what the app will say, check each claim against the data, and get the user's yes. One short exchange here avoids rebuilding a polished app around a wrong or empty point.

**Output (held in the conversation):** the confirmed headline, beats, and limits. Phase 3 writes them into the Story section of `DESIGN.md`.

## Steps

1. **Draft** the headline: one sentence that states the finding, with its number. Draft 3–5 beats, or the count the template's `## Inputs to confirm` sets. Each beat is a claim, the chart that proves it, and the query behind it. Don't write any claim you haven't looked at in the data.
2. **Validate** every query with `query-datasource`, aggregating in the query. Record the date and the number of rows returned. If a result doesn't support its claim, change or drop the claim, not the query.
3. **State what the data doesn't show.** Name at least one limit: a period not covered, a group not in the data, or a cause the data can't establish. It becomes the closing slide, section, or step, and keeps the story honest.
4. **Confirm.** Show the user the headline and the beats in a few lines, and ask whether that is the story they want. Continue only on a yes (on an unattended run, see Skip). If they redirect, redraft once. If the data can't carry the beats, say so and offer the template's `fallback`.

With combined templates, run this for the storytelling part.

## What gets recorded

In `DESIGN.md`, under `## Story` (see [design-spec-template.md](../../3-design/design-spec-template.md)):

```
Headline: West drove 60% of Q3 growth.

| # | Claim | Region | Query | Fields |
|---|---|---|---|---|
| 1 | ... | slide-1 | q_growth_by_region | Region, Sales |

What the data doesn't show:
- ...

Validated: <date>, <rows returned per query>
Confirmed by user: yes | assumed (unattended run)
```

Record only aggregates the story already states: no credentials and no row-level values. **The app's text that depends on a number is still filled from the data at run time, never copied from the spec.** The Story section is a record and a checklist, not content.

## Skip

- **The user already supplied the finding and its evidence** ("the story is that churn doubled after the price change"). Validate it, state the limits, and continue without re-asking.
- **The app already exists and `DESIGN.md` has a Story section**, unless the user asks to change the story.
- **The run is unattended** (scheduled or headless, nobody can reply): still draft, validate, and state the limits, but don't wait for a yes. Record `Confirmed by user: assumed (unattended run)`, list the headline under `## Assumptions`, and continue. If the data can't carry the beats, take the template's `fallback` and say so in one line.
