# Route to a data app template

Use after framing purpose, audience, and decision, and after grounding in what the data can support. This decides what to *offer*. The user still chooses. What they ask for wins.

## 1. The category tag

Each template carries a category tag (see [categories](categories.md)): `general-dashboard` and `what-if` are exploratory, `briefing-deck`, `report`, and `scrollytelling` are storytelling. There is no separate category step and nothing to ask about it. Read the tag from the request and the frame, and let it weigh heavily when you pick templates to offer.

| Signal | Leans toward the tag |
|---|---|
| Viewer will return, filter, try a change, or look things up themselves | Exploratory |
| Author has findings to present, explain, or walk through | Storytelling |
| Unclear | Both tags stay in the running. Offer the best template of each and let the user choose. Don't send a separate question about it |

## 2. Pick templates within a tag

### Exploratory

Offer `general-dashboard` or `what-if` (or both when combining makes sense).

| Question | Template | Variant (general only) |
|---|---|---|
| Is there anything I need to react to now? | `general-dashboard` | monitoring |
| Are we reaching our goals, and how do we do better? | `general-dashboard` | performance |
| Which items, how many, which group? | `general-dashboard` | item |
| What happens if we change this? What would it take to reach a goal? (also: sensitivity, goal seek, break-even) | `what-if` | n/a |
| How are we doing, and why? (no clearer subtype) | `general-dashboard` | monitoring unless the ask is clearly a review or a lookup |

Name the variant in the offer when it is `general-dashboard`. One page that tries to monitor, review performance, and look up items at once does all three poorly. Prefer one variant, or combine as separate linked views.

### Storytelling

| Vehicle | Template |
|---|---|
| Presented live, one message per step | `briefing-deck` |
| Read alone, with reasoning and caveats | `report` |
| Read alone, chart changes with each step | `scrollytelling` |

Persuade maps to `briefing-deck`. Explain maps to `report`. If the only stated goal is attention, say so and still offer one of these three, or no template. Do not invent a template whose only job is to get clicks.

## 3. Data gates

Drop a template whose gate fails. Mention it only if the user asked for it, then say what is missing and offer the fallback.

| Template | Gate | If it fails |
|---|---|---|
| `general-dashboard` | At least two dimensions or two measures worth slicing | Ask for another datasource, or offer a thinner page with what exists |
| `what-if` | At least one outcome measure, one input the viewer can change, and a formula or model that links the input to the outcome | Say which part is missing. If no formula or model links them, say the question cannot be answered honestly yet, and offer to define the model first or use `general-dashboard` |
| `briefing-deck` | At least three findings that can build to a recommendation | Drop; suggest `report` if two findings hold, else settle the insight first |
| `report` | At least two dimensions or two measures, enough for several analyses | Drop; suggest `briefing-deck` if a live walk-through fits |
| `scrollytelling` | A headline finding with 3–6 beats | Drop; suggest `briefing-deck` |

## 4. Score (for you only)

Add points that match the request and the answers. The tag rows are one main factor, not a gate: a strong goal or data signal can outweigh them. Do not show scores to the user.

| Signal | +2 | +1 | −1 |
|---|---|---|---|
| Tag: the viewer will drive (returns, filters, tries changes) | `general-dashboard`, `what-if` | | storytelling-tagged templates |
| Tag: the author will drive (findings to present or explain) | `briefing-deck`, `report`, `scrollytelling` | | exploratory-tagged templates |
| Goal: react now / spot exceptions | `general-dashboard` (monitoring) | | `what-if`, storytelling |
| Goal: review goals on a cadence | `general-dashboard` (performance) | | `what-if` |
| Goal: look up items or groups | `general-dashboard` (item) | | storytelling |
| Goal: what-if / try a change / reach a target | `what-if` | | storytelling |
| Goal: decide in a meeting | `briefing-deck` | `report` | `what-if` |
| Goal: document evidence and caveats | `report` | `briefing-deck` | `what-if` |
| Seen: presented live | `briefing-deck` | | `report`, `scrollytelling` |
| Seen: read alone | `report`, `scrollytelling` | | |
| Seen: checked regularly | `general-dashboard` | `what-if` | storytelling |
| Data: many dims/measures, no headline | `general-dashboard` | | storytelling |
| Data: clear headline with 3–6 beats | `briefing-deck`, `report`, `scrollytelling` | | `what-if` |
| Data: an input the viewer can move, plus an outcome | `what-if` | | |

Ties go to the cheaper build, in this order: `general-dashboard`, `what-if`, `briefing-deck`, `report`, `scrollytelling`.

## 5. What to offer

Hand back:

- The top one to three templates, best first, each with a one-line reason tied to this request and this data. Say in the reason whether the viewer or the author drives, so the tag is visible without a separate question. The offer may span both tags.
- For `general-dashboard`, the variant.
- One marked recommended only if its score clearly leads.
- Combine and no-template as options.
- Closest not picked, in one line, if something scored well but was left out.

Never show the scores or the table. If the user names `insight-chart`, `infographic`, or `animated`, say those are not offered and offer the nearest kept template once. A declined suggestion is recorded once and not argued again.
