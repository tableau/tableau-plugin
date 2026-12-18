# Confirm the insight before building

A storytelling template is only as good as the finding it tells. Before scaffolding, write down what the app will say, check each claim against the data, and get the user's confirmation. This costs one short exchange and avoids rebuilding a polished app around a wrong or empty point. It is Step 3 of [design-flow.md](design-flow.md).

## How much insight each template needs

| Depth | Templates |
|---|---|
| Headline plus 3–5 beats | `briefing-deck`, `report`, `scrollytelling` |
| None here: settle questions and controls instead (design-flow.md, Step 4) | `general-dashboard`, `what-if` |

With no template, skip the checkpoint and follow the normal flow. When templates are combined, run it for the storytelling part.

## Steps

1. **Draft** the headline: one sentence stating the finding, with its number. Draft 3–5 beats: each is a claim, the chart that proves it, and the query behind it. Don't write any claim you haven't looked at in the data.
2. **Validate** every query with `query-datasource`, aggregating in the query. Record the date and the number of rows returned. If a result doesn't support its claim, change or drop the claim, not the query.
3. **State what the data does not show.** Name at least one limit (a period not covered, a group not in the data, a cause the data can't establish). This becomes the closing slide, section, or step, and keeps the story honest.
4. **Confirm.** Show the user the headline and the beats in a few lines and ask whether that is the story they want. Proceed only on a yes. If they redirect, redraft once. If the data can't carry the beats, say so and offer the fallback from the gate table in [routing.md](templates/routing.md) (`report` if two findings hold, `briefing-deck` for `scrollytelling`, otherwise settle the insight first).

Then write it down, and only then scaffold.

## `insight.md`

Save it as `Resources/.agents/insight.md` once the workspace exists (hold it in the conversation until then). It follows the `Resources/.agents/README.md` no-secrets rule: no credentials, no row-level values, only aggregates the story already states.

```
# Insight

Headline: West drove 60% of Q3 growth.

## Beats
1. claim | chart | query | fields
2. ...

## What the data does not show
- ...

Validated: <date>, <rows returned per query>
Confirmed by user: yes
```

The file holds the claims and where they came from. **The app's text that depends on a number is still filled from the data at run time, never copied from `insight.md`.** The file is a record and a checklist, not content.

## When it is skipped

Skip the checkpoint when:

- the user already supplied the finding and its evidence ("the story is that churn doubled after the price change"). Validate it, state the limits, and continue without re-asking;
- the app already exists and `insight.md` is there, unless the user asks to change the story.
