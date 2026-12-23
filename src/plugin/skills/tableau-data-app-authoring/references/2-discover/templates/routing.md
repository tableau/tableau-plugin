# Phase 2a: Route to a template, then confirm its inputs

Use this after Phase 1 (frame and ground). It decides which templates to *offer*, records the user's pick, and then asks the extra inputs that template needs. The user chooses, and what they ask for wins over any template default. The look is chosen in the same message; see [design-tokens/routing.md](../design-tokens/routing.md).

**Output (held in the conversation):** the `Template:`, `Variant:`, and `Combined with:` values, and the template's confirmed inputs.

## The templates

Each template is a folder named by its key, holding `template.md` and, where the build needs them, a `resources/` folder of files to copy into the app. Those files may include a **shell**, a ready-made frame around the content (the Slide Deck's deck stage); a template that has one describes it in a `## Shell` section ([design-system.md](../../3-design/design-system.md), Style layers). Each `template.md` starts with frontmatter that holds everything used to select it. Read the frontmatter of all five first. Read a template's body only once it is picked or is a close candidate.

| `name` | File |
|---|---|
| `general-dashboard` | [general-dashboard/template.md](general-dashboard/template.md) |
| `what-if` | [what-if/template.md](what-if/template.md) |
| `briefing-deck` | [briefing-deck/template.md](briefing-deck/template.md) |
| `report` | [report/template.md](report/template.md) |
| `scrollytelling` | [scrollytelling/template.md](scrollytelling/template.md) |

| Field | Meaning |
|---|---|
| `name` | The canonical key. It is the value recorded as `Template:` and sent to `scaffold-data-app` as `template`. Never send an alias, a label, a category, or a variant |
| `label` | The name to show the user |
| `description` | What the template is, for you to turn into a one-line reason tied to this user's request and data |
| `category` | `exploratory` or `storytelling`: the tag (see below) |
| `drives` | `viewer` or `author` |
| `seen_as` | How it is typically seen: `presented-live`, `read-alone`, `checked-regularly`, `working-session` |
| `goals` | Goal signals it serves; they match the Goal rows in Score |
| `variants` | Named variants; the offer names one (only `general-dashboard` has them) |
| `aliases` | Words a user may type to mean this template |
| `data_gate` | The minimum the data must support |
| `fallback` | What to offer when the gate fails |
| `inputs` | What Phase 2b must confirm before design; the detail is in the file's `## Inputs to confirm` |
| `combines_with` | Templates it is often joined to |
| `build_cost` | Tie-break order; 1 is the cheapest build |

To add a template, add a folder `<name>/` with a `template.md` that has the same frontmatter fields and sections, put any build files under `<name>/resources/` (and a `## Shell` section if they include a shell), and add a row to the table above. It must be a key the scaffold accepts.

## 1. The category tag

The tag says who controls the experience. The template says how the app is laid out. The tag isn't a choice the user makes, and it isn't recorded for the app: the app records only its template. There is no category question.

| | Exploratory | Storytelling |
|---|---|---|
| Who drives | The viewer | The author |
| What it says | No opinion about the findings. It gives people the tools to ask their own questions and draw their own conclusions | A point of view. The author has insights, or is about to gather them, and wants the audience to take them away |
| How it is used | Revisited: the questions stay and the numbers change. It can trigger an action outside Tableau from a data point | Read or presented for a particular audience, as a narrative with data, visualization, and call-outs as evidence |
| Built around | The questions viewers will bring, and the controls to answer them | The insight, the narrative, and the evidence behind each claim |
| Interaction | Rich: the viewer adjusts and compares | Light: the author controls the order |
| Headline | Updates as the viewer explores | A fixed message, stated up front |
| Main risk | Clutter, controls with no way in, reading a pattern as proof of cause | A pile of charts with no message, or a claim the data doesn't support |

Read the tag from the request and the frame:

| Signal | Leans toward |
|---|---|
| The viewer will return, filter, try a change, or look things up themselves | Exploratory |
| The author has findings to present, explain, or walk through | Storytelling |
| Unclear | Both stay in the running. Offer the best template of each |

A practice that fits one tag is often wrong for the other, so the tag weighs heavily in the offer.

## 2. Pick within a tag

**Exploratory.** The question decides the template, and for `general-dashboard`, the variant:

| Question | Template | Variant |
|---|---|---|
| Is there anything I need to react to now? | `general-dashboard` | monitoring |
| Are we reaching our goals, and how do we do better? | `general-dashboard` | performance |
| Which items, how many, which group? | `general-dashboard` | item |
| What happens if we change this? What would it take to reach a goal? | `what-if` | |
| How are we doing, and why? (no clearer subtype) | `general-dashboard` | monitoring, unless the ask is clearly a review or a lookup |

One page that tries to monitor, review performance, and look up items at once does all three poorly. Prefer one variant, or combine them as separate linked views.

**Storytelling.** The vehicle decides the template:

| Vehicle | Template |
|---|---|
| Presented live, one message per step | `briefing-deck` |
| Read alone, with reasoning and caveats | `report` |
| Read alone, the chart changes with each step | `scrollytelling` |

Persuade maps to `briefing-deck`. Explain maps to `report`. If the only stated goal is attention, say so and still offer one of these three, or no template.

## 3. Data gates

Check each candidate's `data_gate` against the Phase 1 profile. Drop a template whose gate fails. Mention it only if the user asked for it, then say what is missing and offer its `fallback`.

`what-if` is the strict one: if no formula or model links the input to the outcome, the question can't be answered honestly yet. Say so, and offer to define the model first or use `general-dashboard`.

## 4. Score (for you only)

Add points for the signals that match the request and the answers. The tag rows are one main factor, not a gate: a strong goal or data signal can outweigh them. Never show scores to the user.

| Signal | +2 | +1 | −1 |
|---|---|---|---|
| Tag: the viewer will drive | `category: exploratory` | | `category: storytelling` |
| Tag: the author will drive | `category: storytelling` | | `category: exploratory` |
| Goal: react now / spot exceptions | `general-dashboard` (monitoring) | | `what-if`, storytelling |
| Goal: review goals on a cadence | `general-dashboard` (performance) | | `what-if` |
| Goal: look up items or groups | `general-dashboard` (item) | | storytelling |
| Goal: try a change / reach a target | `what-if` | | storytelling |
| Goal: decide in a meeting | `briefing-deck` | `report` | `what-if` |
| Goal: document evidence and caveats | `report` | `briefing-deck` | `what-if` |
| Seen: matches a template's `seen_as` | that template | | |
| Data: many dimensions and measures, no headline | `general-dashboard` | | storytelling |
| Data: a clear headline with 3–6 beats | storytelling | | `what-if` |
| Data: an input the viewer can move, plus an outcome | `what-if` | | |

Ties go to the lower `build_cost`.

## 5. Make the offer

Send **one message with two questions**: the template (below) and the look ([design-tokens/routing.md](../design-tokens/routing.md)). Use the host's structured question tool if it has one, otherwise a short numbered list, in the user's words for the app.

- Offer the top one to three templates, best first, by `label`. Give each a one-line reason drawn from its `description` and tied to this request and data, and say whether the viewer or the author drives.
- For `general-dashboard`, name the variant.
- Mark one as recommended only if its score clearly leads.
- Also offer **combine** and **no template**, and say the user can just type a template name or an alias.
- In one line, name the closest template you left out, if something scored well.

> **1. Which template fits? (based on 14 monthly periods across 3 regions)**
> 1. **Slide Deck** (you drive): slides you click through, one message each. You have three findings that build to a recommendation. *(Recommended)*
> 2. **General dashboard, performance variant** (viewers drive): key numbers and drill-down people check against goals.
> 3. **No template**: I'll design the layout around what you describe.
>
> Closest one I left out: **What-if**, since nothing here is an input you can change. You can also combine templates, or just type the one you want.
>
> **2. What look should it have?** *(see design-tokens routing)*
>
> Reply with numbers or free text. "Skip" takes the recommended answers.

- Don't paste template files or scores. They are for you.
- "You pick": choose the best template and the default look, say which in one line, and continue.
- A declined suggestion is recorded once and not argued again.
- Don't offer `insight-chart`, `infographic`, or `animated`. If the user names one, say it isn't offered and offer the nearest template once.
- A request for a `.pptx`, PDF, or video file can't be met: the output is a Tableau data app. Say so plainly, then offer `briefing-deck` for slides or `report` for a document.

### When to skip the template question

- **The user names a template** (by `name`, `label`, or an `aliases` entry) or says "no template" or "custom design". Check its `data_gate`, say in one line that you skipped the question and why, and still ask the look question and Phase 2b.
- **Describing what the app should show isn't naming a template.** "Sales by region with a filter" still gets the offer. Treat a request as a described design only when it fixes the layout in detail ("a left nav, three tabs, and a map on the first"). When unsure, ask.
- **Unattended run:** take the best-scoring template (or none), say so in one line, and continue.

## 6. Confirm the template's inputs (Phase 2b)

After the pick, each template needs a few inputs before it can be designed. Its frontmatter `inputs` lists them, and its `## Inputs to confirm` section says how to settle each.

| Template | Inputs | How |
|---|---|---|
| `general-dashboard` | Variant, 2–5 ranked questions, flag thresholds (monitoring) | [general-dashboard/template.md](general-dashboard/template.md#inputs-to-confirm) |
| `what-if` | Outcome, scope, questions offered, levers, cases, baseline, model | [what-if/template.md](what-if/template.md#inputs-to-confirm) |
| `briefing-deck`, `report`, `scrollytelling` | Headline, 3–5 beats, limits | [confirm-story.md](confirm-story.md) |
| No template | None beyond Phase 1 | Phase 3 ranks the questions from the frame |

- Draft each input from the frame and the profile, and ask for all of them in **one message**, with a suggested answer for each. Skip any the user already gave.
- **Combined templates:** ask the inputs of each, plus what the viewer meets where they join. For example, a deck that ends in a dashboard hands over its filters, selection, or lever starting points.
- The only inputs you may not fill with a suggestion are a what-if model and a storytelling claim the data doesn't support. Those stop the flow until settled.

## Record

Hold these until the spec is written in Phase 3:

```
Template: <name> | none
Variant: <variant>              (only when the template has variants)
Combined with: <names, or none>
```

When templates are combined, `Template:` holds the lead template (the one that sets the shape of the page), and `Combined with:` lists the rest. Some template files mention an explorer ending: record it as `Combined with: general-dashboard`, with the join named in the spec.
