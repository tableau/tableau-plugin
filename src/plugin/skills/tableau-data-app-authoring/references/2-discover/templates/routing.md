# Phase 2a: Route to a template, then confirm its inputs

Use this after Phase 1 (frame and ground). It decides which templates to *offer*, records the user's pick, and then asks the extra inputs that template needs. The user chooses, and what they ask for wins over any template default. The look is chosen in the same message; see [design-tokens/routing.md](../design-tokens/routing.md).

**Output (held in the conversation):** the `Template:`, `Variant:`, and `Combined with:` values, and the template's confirmed inputs.

## The templates

**Every folder in this directory that holds a `template.md` is a template**, and the folder name is its key. Nothing else lists them: find them by listing this directory. Read the frontmatter of every template first. Read a template's body only once it is picked or is a close candidate.

Nothing outside this directory names a template to decide what to do. Every later phase reads the picked template's own sections (below), so a new template folder plugs into the whole flow.

### Frontmatter

| Field | Meaning |
|---|---|
| `name` | The canonical key, the same as the folder name. It is the value recorded as `Template:` and sent to `scaffold-data-app` as `template`. Never send an alias, a label, a category, or a variant |
| `label` | The name to show the user |
| `description` | What the template is, for you to turn into a one-line reason tied to this user's request and data |
| `category` | `exploratory` or `storytelling`: the tag (section 1) |
| `drives` | `viewer` or `author` |
| `seen_as` | How it is typically seen: `presented-live`, `read-alone`, `checked-regularly`, `working-session` |
| `signals` | The signal ids (section 4) it fits: `strong` (+2), `partial` (+1), and `against` (−1). Each list may be empty or left out |
| `variants` | A map from each variant name to the signal ids that pick it (`{}` when the template has none). A variant's signals score as `strong` for the template. The first variant is the default |
| `aliases` | Words a user may type to mean this template |
| `data_gate` | The minimum the data must support |
| `fallback` | What to offer when the gate fails |
| `inputs` | What Phase 2b must confirm before design; the detail is in the file's `## Inputs to confirm` |
| `combines_with` | Templates it is often joined to |
| `build_cost` | Tie-break order; 1 is the cheapest build |

### Body sections

Each later phase reads these sections of the picked template, by these exact headings. A template that doesn't need an optional section leaves it out, and the phase skips that step.

| Section | Required | Read by | Holds |
|---|---|---|---|
| `# <label>` and an intro | yes | everyone | What the template is, in a few lines |
| `## Inputs to confirm` | yes | Phase 2b (section 6) | What to ask before design and how to settle each. A storytelling template points to [confirm-story.md](confirm-story.md) and adds only what differs (such as the beat count) |
| `## Purpose` | no | Phase 3 | Goal, task, audience |
| `## Layout or structure` | yes | Phase 3 | The parts and the job of each |
| `## Primary interaction` | yes | Phase 3 | How the viewer moves through it |
| `## Typography` | no | Phase 3 and 4 | The template's type scale, layer 2 ([design-system.md](../../3-design/design-system.md), Style layers). Without it, the default scale applies |
| `## Shell` (any heading that starts this way) | no | Phase 4 ([author-app.md](../../4-build/author-app.md)) | A ready-made frame around the content, shipped in `resources/`: which files to copy, how to wire them, and build notes. Its root carries `data-shell`, and each content container inside it carries `data-shell-content`, so the preview check can leave the shell out |
| `## Spec sections` | no | Phase 3 ([design-data-app.md](../../3-design/design-data-app.md), Step 6) and [verify-spec.md](../../3-design/verify-spec.md) | The sections this template adds to `DESIGN.md`, what each records, and a **Checks** list that verify-spec applies |
| `## Practices for this template` | yes | Phase 3 and Phase 4 ([verify-app.md](../../4-build/verify-app.md)) | The rules particular to this template |
| `## Verify` | no | Phase 4 ([verify-app.md](../../4-build/verify-app.md), Template) | App checks particular to this template, each with how to check it |
| `## Tricky builds` | no | Phase 4 | What is hard to build and how to approximate it |
| `## When to choose it` | no | this phase | How it compares with nearby templates |
| `## What stays and what responds` | yes | Phase 3 and [data-binding.md](../../4-build/data-binding.md) | What the author fixes and what the viewer changes |
| `## Combining` | yes | Phase 2b and 3 | Which templates it joins and what carries across the join |

### Add a template

1. Add a folder `<name>/` with a `template.md` that has every frontmatter field and the required sections above. Use only signal ids from section 4; add a new id there if none fits, and score existing templates against it only if they clearly fit or clash.
2. Put any files the build copies under `<name>/resources/`, and describe them in a `## Shell` section if they frame the content.
3. Make sure the key is one `scaffold-data-app` accepts. The server's list is outside this repo; until it includes the key, the flow still works and leaves `template` out (see Pass the template to the scaffold).

No other file in the skill changes. Optionally, name the new template where the skill's description and the `tableau-about` skill give examples of templates.

## 1. The category tag

The tag says who controls the experience. The template says how the app is laid out. The tag isn't a choice the user makes, and it isn't recorded for the app: the app records only its template. There is no category question.

| | Exploratory | Storytelling |
|---|---|---|
| Who drives | The viewer | The author |
| What it says | No opinion about the findings. It gives people the tools to ask their own questions and draw their own conclusions | A point of view. The author has insights, or is about to gather them, and wants the audience to take them away |
| How it is used | Revisited: the questions stay and the numbers change. It can trigger an action outside Tableau from a data point | Read or presented for a particular audience, as a narrative with data, visualization, and call-outs as evidence |
| Goal | Let people find their own answer | Persuade, explain, or engage |
| Built around | The questions viewers will bring, and the controls to answer them | The insight, the narrative, and the evidence behind each claim |
| Interaction | Rich: the viewer adjusts and compares | Light: the author controls the order |
| Headline | Updates as the viewer explores | A fixed message, stated up front |
| Main risk | Clutter, controls with no way in, reading a pattern as proof of cause | A pile of charts with no message, or a claim the data doesn't support |

Exploratory matches live, revisited displays: the viewer finds the answer, the design stays subtle, and interaction does the work. Storytelling matches snapshot displays: the author has a message, interaction is light, and the point is stated up front.

The tag also decides behavior: a storytelling template gets the story check ([confirm-story.md](confirm-story.md)) before the app is designed, and a `## Story` section in `DESIGN.md`.

Read the tag from the request and the frame:

| Signal | Leans toward |
|---|---|
| The viewer will return, filter, try a change, or look things up themselves | Exploratory |
| The author has findings to present, explain, or walk through | Storytelling |
| Unclear | Both stay in the running. Offer the best template of each |

A practice that fits one tag is often wrong for the other, so the tag weighs heavily in the offer. Don't restate this table inside a template file.

## 2. Pick within a tag

Within a tag, the signals in section 4 decide. An exploratory question ("is there anything I need to react to now?", "what would it take to reach the goal?") maps to goal signals. A storytelling vehicle maps to `seen_as`: presented live, or read alone.

For a template with variants, name the variant whose signals match the request, or the first variant when none clearly does. One page that tries to do the jobs of several variants does them all poorly. Prefer one variant, or combine them as separate linked views.

If the only stated goal is attention, say so and still offer a storytelling template, or no template.

## 3. Data gates

Check each candidate's `data_gate` against the Phase 1 profile. Drop a template whose gate fails. Mention it only if the user asked for it, then say what is missing and offer its `fallback`.

A gate that needs something the data can't show by itself, such as a formula or model that links an input to an outcome, is strict: without it the question can't be answered honestly yet. Say so, and offer the template's `fallback`.

## 4. Score (for you only)

Add points for the signals that match the request and the answers. The tag rows are one main factor, not a gate: a strong goal or data signal can outweigh them. Never show scores to the user.

**Fixed rows:**

| Signal | +2 | −1 |
|---|---|---|
| The viewer will drive | `category: exploratory` | `category: storytelling` |
| The author will drive | `category: storytelling` | `category: exploratory` |
| How it will be seen matches a template's `seen_as` | that template | |

**Signal ids.** For each id that matches, a template scores +2 if the id is in its `signals.strong` (or in one of its `variants`), +1 if in `signals.partial`, and −1 if in `signals.against`.

| Id | Matches when |
|---|---|
| `react-now` | The goal is to react now or spot exceptions |
| `how-are-we-doing` | The goal is "how are we doing, and why?", with no clearer subtype |
| `review-goals` | The goal is to review progress toward goals on a cadence |
| `look-up-items` | The goal is to look up items, count them, or group them |
| `try-a-change` | The goal is to try a change and see what happens |
| `reach-a-target` | The goal is to find what it would take to reach a target |
| `decide-in-a-meeting` | The goal is a decision in a meeting |
| `persuade` | The goal is to persuade an audience |
| `document-evidence` | The goal is to document the evidence and caveats |
| `explain` | The goal is to explain a finding to readers |
| `engage` | The goal is to hold a reader's attention through a story |
| `many-fields-no-headline` | The data has many dimensions and measures, and no headline finding yet |
| `headline-and-beats` | The data shows a clear headline with 3–6 supporting beats |
| `lever-and-outcome` | The data has an input the viewer can move, plus an outcome it drives |

Ties go to the lower `build_cost`.

## 5. Make the offer

Send **one message with two questions**: the template (below) and the look ([design-tokens/routing.md](../design-tokens/routing.md)). Use the host's structured question tool if it has one, otherwise a short numbered list, in the user's words for the app.

- Offer the top one to three templates, best first, by `label`. Give each a one-line reason drawn from its `description` and tied to this request and data, and say whether the viewer or the author drives.
- For a template with variants, name the variant.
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
- A request for a `.pptx`, PDF, or video file can't be met: the output is a Tableau data app. Say so plainly, then offer the nearest template: one seen `presented-live` for slides, or `read-alone` for a document.

### When to skip the template question

- **The user names a template** (by `name`, `label`, or an `aliases` entry) or says "no template" or "custom design". Check its `data_gate`, say in one line that you skipped the question and why, and still ask the look question and Phase 2b.
- **Describing what the app should show isn't naming a template.** "Sales by region with a filter" still gets the offer. Treat a request as a described design only when it fixes the layout in detail ("a left nav, three tabs, and a map on the first"). When unsure, ask.
- **The app already exists:** keep the `Template:`, `Variant:`, and `Combined with:` lines in its `DESIGN.md`, and don't re-offer templates unless the user asks to change. An older file may have a `Category:` line; ignore it, since the template carries the tag. Changing the template is a new design pass from this phase, and needs the user's yes before any file changes.
- **Unattended run:** take the best-scoring template (or none), say so in one line, and continue.

## 6. Confirm the template's inputs (Phase 2b)

After the pick, each template needs a few inputs before it can be designed. Its frontmatter `inputs` lists them, and its `## Inputs to confirm` section says how to settle each. With no template, there is nothing beyond Phase 1: Phase 3 ranks the questions from the frame.

- Draft each input from the frame and the profile, and ask for all of them in **one message**, with a suggested answer for each. Skip any the user already gave.
- **Combined templates:** ask the inputs of each, plus what the viewer meets where they join (see each template's `## Combining`). For example, a deck that ends in a dashboard hands over its filters, selection, or lever starting points.
- The only inputs you may not fill with a suggestion are the ones a template's `## Inputs to confirm` marks as such (a model that can't be invented, for example) and a storytelling claim the data doesn't support. Those stop the flow until settled.

## Record

Hold these until the spec is written in Phase 3:

```
Template: <name> | none
Variant: <variant>              (only when the template has variants)
Combined with: <names, or none>
```

When templates are combined, `Template:` holds the lead template (the one that sets the shape of the page), and `Combined with:` lists the rest. A template file that mentions an explorer ending (`Ends in explorer: yes`) means another template joined at the end: record it in `Combined with:`, with the join named in the spec.

## Pass the template to the scaffold

`scaffold-data-app` takes an optional `template`. Send the key from `Template:` and nothing else:

- **The key only.** Use the canonical `name` (`briefing-deck`, not "deck" or "slides"). Never send a category name (`exploratory`, `storytelling`), a label, an alias, or the variant.
- **Combined templates:** send the lead template.
- **`none`:** omit `template`.
- **Only if the tool accepts it.** Send `template` only when the tool's schema lists it and the key is one of its allowed values. If the parameter is missing (the server has templates switched off) or its allowed values don't include the key (an older server, or a template added here first), omit it and carry on. Don't ask the user about it and don't change the template.
- **If a call is rejected over `template`:** retry once without it and say so in one line.
- **Every scaffold call.** The first call, the retry after an expired link, the allow-list refresh, and a re-scaffold to add a datasource all send the same `Template:` value. On a later call, read it from `DESIGN.md`.
- **Ignore what comes back.** If the result echoes `template` or lists available templates, don't act on it. The offer is made from this directory, not from the server.
