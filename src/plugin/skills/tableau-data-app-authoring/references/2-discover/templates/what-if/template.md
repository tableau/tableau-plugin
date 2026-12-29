---
name: what-if
label: What-if
description: >-
  Levers the viewer moves to see what a model says happens to an outcome,
  compared with a fixed baseline that stays visible. Covers sensitivity, named
  cases, goal seek ("what would it take"), and driver ranking. The viewer
  drives. Needs a formula or model that links the levers to the outcome.
category: exploratory
drives: viewer
seen_as: [checked-regularly, working-session]
signals:
  strong: [try-a-change, reach-a-target, lever-and-outcome]
  against: [react-now, review-goals, decide-in-a-meeting, document-evidence, headline-and-beats]
variants: {}
aliases: [what-if, scenario, simulator, sensitivity, levers, goal seek, break-even, "try changing …", "if we set …", "what would it take to …"]
data_gate: >-
  At least one outcome measure, one input the viewer can change, and a formula
  or model that links the input to the outcome.
fallback: >-
  Say which part is missing. With no model, offer to define the model first, or
  use general-dashboard.
inputs: [outcome, scope, questions-offered, levers, cases, baseline, model]
combines_with: [general-dashboard, briefing-deck, report]
build_cost: 2
---

# What-if

What happens if we change this, and what would it take to reach a goal? Covers sensitivity, case comparison, goal seek, and driver ranking, not only named scenarios. A fixed baseline stays visible for comparison. The template is generic: no sample domain, no sample story.

This file adds only what is particular to a what-if app. Generic layout, chart, and look rules are in [3-design/](../../../3-design/design-data-app.md).

## Purpose

- **Goal.** Let people try a change and see what the model says, without claiming the result is observed fact.
- **Task.** Adjust inputs the decision can move, compare to the unchanged case, find how far an assumption can move before the answer changes, and settle on a defensible range or plan.
- **Audience.** Decision makers and analysts who need to explore trade-offs before acting, often without an analyst at hand.
- **Questions it serves.** Four kinds, which the spec names by these words:
  - **Sensitivity:** "If this input changes, what happens to the outcome?"
  - **Case comparison:** "How do these named sets of assumptions compare?"
  - **Goal seek:** "What inputs reach this target, within these limits?"
  - **Driver ranking:** "Which inputs move the outcome most?"

## Inputs to confirm

Ask these in Phase 2b, in one message, with a suggestion drawn from the frame and the profile for each. They are the parts most often lost when a what-if is drafted from a one-line request, and the app can look right while answering a different question.

1. **Outcome:** the outcome field, its direction (higher or lower is better), and the goal, if any.
2. **Scope:** the segment or slice the model covers.
3. **Questions offered:** which of sensitivity, case comparison, goal seek, and driver ranking. Case comparison is the default. Goal seek, sensitivity, and driver ranking stay off unless the decision asks for them. For goal seek, also the objective and the bounds on each lever.
4. **Levers:** each lever's meaning, range, and the basis for the range (history, a policy or contract limit, a capacity, or the user's judgment), plus any dependencies between levers.
5. **Cases:** about three to five named cases, and which levers each one changes.
6. **Baseline:** what the unchanged case is (usually the current observed values).
7. **Model:** the formula or method that links the levers to the outcome, and a reliability measure if one exists (otherwise it is "unverified"). **If there is no formula or model, stop and ask.** Say so, and offer to define the model first. This is the one input you may not fill with a suggestion, because the model can't be invented: it stops the flow until it is settled.

Break-even points and reliability are recorded only when the model or the user supplies them. Otherwise mark them unverified.

## Layout or structure

| Part | Job |
|---|---|
| Header | Decision under test, scope (the segment or slice the model covers), and how to reset |
| Baseline strip | The unchanged case, always visible |
| Levers | The inputs the viewer can move, each with meaning, range, and where the range comes from |
| Cases | Named presets and saved cases (about three to five) |
| Outcome | Result of the current case, difference from baseline, gap to the goal, and how far to trust it (when the model or the user supplies a reliability measure) |
| Sensitivity (optional) | One-input swings ranked by effect, clearly labeled as sensitivity |
| Plan (optional) | A goal-seek result: objective, limits, and each lever's change. Labeled calculated |
| Driver ranking (optional) | Which levers move the outcome most in the model |
| Model note | One place for formulas, assumptions, reliability, and limits |
| Provenance | Datasource name, as-of time, and that what-if numbers are not writes to the datasource |

Include an optional part only when the decision needs it. Most apps need levers, cases, and outcome; add the others when the user's question asks for them.

## Primary interaction

Move a lever, switch or save a named case, reset to baseline. One edit updates every dependent result together, with a live readout while changing. Linked views stay in sync.

Secondary: run a goal seek within stated limits, save its plan as a case, and start a sensitivity sweep from any case. Results flow from one step to the next instead of being retyped. Reason: people rarely stop after one question; they find a plan, then test how robust it is.

## Spec sections

Add a `## Model` section to `DESIGN.md`. It records every input from Inputs to confirm, plus the model's limits and a source tag for every figure (Two stores, below):

```markdown
## Model
Outcome (field, direction, goal); scope; questions offered; levers (meaning,
range, range basis, dependencies); cases (name, levers); baseline; goal-seek
objective and bounds; formula or method; reliability (or "unverified"); limits;
figures with source tags (observed | override | calculated) and their inputs.
```

In the Data map, tag every figure `observed`, `override`, or `calculated`, and keep the observed store and the what-if store apart.

**Checks** ([verify-spec.md](../../../3-design/verify-spec.md)):

- [ ] The Model section has the outcome, direction and goal, scope, questions offered, each lever's range and its basis, cases, baseline, the formula or method, reliability or "unverified", and limits.
- [ ] Every figure carries a source tag.
- [ ] Goal seek, if offered, has an objective and a bound on every lever.
- [ ] The observed and what-if stores are separate.

## Practices for this template

### Cases and baseline

- A fixed baseline stays visible and is not overwritten by a case. Each case is independent. Reset returns to the baseline.
- Keep a handful of named cases (about three to five), each changing a small set of drivers that belong together. A case that only nudges one minor input does not earn a place. Reason: viewers satisfice; more cases bury the comparison instead of informing it.
- Pair assumptions that belong together. An optimistic case pairs favorable drivers; a pessimistic case pairs the reverse. Do not mix an unrelated strategy change into a pure assumption case unless that is the point, and then name it.
- A saved case stores lever values, scope, and the as-of time of the data it was built on, not its results. Results recompute from the current observed store. If the data has refreshed since the case was saved, the case says so. Reason: a stored result goes stale silently.

### Levers

- Levers are the inputs the decision can move. Each has a plain-language meaning, a range, and what it does not change.
- Prefer a small set of core drivers over dozens of line-item tweaks. A lever with little effect on the outcome does not earn a place; driver ranking, if available, can pick them. Reason: more controls do not make a better what-if tool, and each extra lever multiplies the combinations a viewer must track.
- Each range has a stated basis: history, a policy or contract limit, a capacity, or the user's judgment. A range with no basis, such as a default ±10%, is labeled a guess. Reason: a ranking of drivers is only as good as the ranges behind it.
- Record levers that depend on each other. Do not let two dependent levers be set independently into a combination that cannot happen; move them together in a case, or tie one to the other in the model.
- When a lever is set outside what the data covers, the outcome says it is an extrapolation.

### How numbers are labeled

- Show the outcome, the difference from the baseline, and the gap to the goal.
- Name every figure as observed, baseline, case, plan, target, or projection. A what-if headline states the condition ("if this lever is here").
- Where a goal exists and the model can compute it, or the user supplies it, the spec records each core lever's break-even point: the value at which the outcome crosses the goal, with the others at baseline. It tells the viewer how much room an assumption has. If the model cannot compute it and the user has not given one, leave it out or mark it unverified. Do not estimate a break-even. Reason: "how far can this slip before the answer changes" is often the real question, and a made-up answer to it is worse than none.
- If the model gives an error or interval, show the what-if result with it, in numbers. Round to the precision the model supports. Reason: a lone figure invites false precision, and numeric ranges cost little trust, while vague verbal hedges cost more.
- Do not shade a band between cases. Do not call a one-input range a confidence interval.
- Do not treat the baseline as automatically the most likely outcome.

### Sensitivity versus case

- Sensitivity moves one input across a declared low and high while the others stay at the baseline, and ranks inputs by how far the result moves.
- A case moves a related set of inputs together.
- Say which one the view is. Do not present a one-input swing as the likely range of outcomes.
- One-at-a-time sensitivity misses inputs that act together. Say so in the model note, and use a case to test a combination that matters.

### Goal seek and optimizers

- Goal seek is not the default. Offer it when the decision is "what would it take to reach this" or a combination under a constraint.
- Before solving, the spec names the objective (maximize, minimize, or reach a target) and the limits on each lever. Every lever in the solve has a bound. Reason: an unbounded solve can return a change no one would make, and the plan looks authoritative anyway.
- The plan shows each lever's baseline value, planned value, and change, and is labeled calculated, not observed. It can be saved as a case.
- The author sets the allowed bounds. The viewer can tighten them, not widen them.
- Goal seek is the mode people find hardest. The plan part says in one line what was solved for and under which limits.

### Driver ranking

- Driver ranking shows which levers move the outcome most in this model. It is a property of the model, not proof that pulling a lever causes the change. Label it that way.

### Weights

- A weighted average of cases needs probabilities the user supplied. If the weights are a guess, label them as a guess.

### Model honesty

- Explain the model in one place. The canvas stays data, controls, and legends.
- Record what is calculated, what is assumed, and what the data cannot prove.
- When the model or the user supplies a reliability measure (fit, error, interval, back-test), state next to the outcome in plain words how far to trust it and what to do if trust is low, such as gathering more data or testing a smaller change. A fit score alone does not tell a viewer what to do. Reason: people will not follow a prediction blindly, and they should not.
- When no reliability measure exists, say the reliability is unverified. Do not infer one from the data or the formula.
- The viewer does not have to understand the formula to read the result. The spec still records the formula.

### Two stores, so a what-if cannot overwrite a query

A what-if changes inputs. The spec keeps queried numbers and what-if numbers apart. The screen reads a derived view, never a mutated query result.

| Store | Holds | Who writes |
|---|---|---|
| **Observed** | Aggregates from the datasource | Only a query. A lever, a saved case, or a reset never writes here. A refresh replaces this store and leaves the what-if store as it is |
| **What-if** | Baseline inputs, each case's levers, overrides, scope, and as-of time | Saving a case saves this store. Reset clears it. It is not a second copy of the datasource |
| **Derived view** | What the screen draws | Built from the two stores. Never written back to the query, the extract, or the observed store |

Every number on the page gets a source tag in the spec:

| Tag | Meaning |
|---|---|
| `observed` | Came from a query into the observed store |
| `override` | A value the viewer set in the what-if store |
| `calculated` | A formula, model, or solver over observed and/or override inputs |

List each figure with its tag, the inputs it uses, and which store they come from. An override is labeled as an override. A calculated value names its formula or method in the model note. If a result cannot be tagged, it does not go on the page.

## Tricky builds

Native Tableau parameters can approximate a few levers and a single case switch. A coded data app is the usual vehicle when many levers, saved cases, chaining between steps, goal seek, or an optimizer are required. Native parameters have no solver, so goal seek needs a model or solver outside the workbook; name it in the model note. Keep the observed store and the what-if store as separate structures in the design. Do not write what-if results into the published datasource. If a simulation engine is used, name it in the model note and still tag every on-screen number.

In code ([data-binding.md](../../../4-build/data-binding.md), Binding A), the two stores map onto `data` and `state`:

- `data` is the **observed store**. Only `runQueries` writes it. A lever, a saved case, or a reset never does. A refresh replaces `data` and leaves what-if state alone.
- `state` holds the **what-if store**: baseline inputs, each case's levers, overrides, scope, and as-of time. Saving a case saves this. Reset clears it.
- The **derived view** is computed inside `render()` from both and is never assigned back to `data`, the query, or the datasource.
- Every figure drawn carries its source tag from the spec (`observed`, `override`, or `calculated`). Build figures as `{ value, tag }` so a number with no tag can't reach the screen.

## When to choose it

| Choose | When |
|---|---|
| This template | The decision is "what if we change this?" or "what would it take?", and a formula or model links the levers to the outcome |
| `general-dashboard` instead | The viewer needs to scan status, review goals, or look up items without changing model inputs |
| A storytelling template instead | The author already has a fixed recommendation to present |

If no formula or model links the inputs to the outcome, this template cannot answer the question honestly. Say so, and offer to build the model first or use `general-dashboard`.

## What stays and what responds

| Stays (author) | Responds (viewer) |
|---|---|
| Baseline definition, formulas, allowed levers, ranges, and range bases | Lever values, active case, saved cases |
| Source tags, model note, and reliability statement (or that it is unverified) | Which case is compared to the baseline |
| Questions offered, objective, and outer bounds for goal seek | Tighter bounds within the outer ones, whether to apply a calculated plan, and which case starts a sensitivity sweep |

## Combining

Often follows a storytelling deck or report once the audience wants to try the recommendation themselves. Carry the outcome field and the levers the story named.

Often comes before a storytelling template once a case is chosen. Carry the case as a named condition with its source tags and as-of time, not as a bare number.

Can sit beside a `general-dashboard` item or monitoring view when a selection sets the starting scope for the what-if app. Name the join in the spec.
