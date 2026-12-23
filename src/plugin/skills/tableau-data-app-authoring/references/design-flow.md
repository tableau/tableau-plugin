# Design the app before scaffolding

Run this once for each **new** app, after Preflight and before `scaffold-data-app`. It settles who the app is for, what the data can support, which template fits, what the app looks like, and, for a story, what it will say. It then writes that down as the design spec.

Treat the app as an **internal product** by default. There is no spec confirmation step: once the questions below are answered, call `scaffold-data-app` and run scaffold, wire, and author without further interruption. If the user asks to review the design first, show a short summary (template and variant, what stays fixed and what the viewer controls, the fields and chart for each question, findings left out, assumptions) and wait for a yes.

This flow, the five templates under [templates/](templates/categories.md), and the shared guides it reads ([intake-and-data.md](intake-and-data.md), [chart-selection.md](chart-selection.md), [layout-and-interaction.md](layout-and-interaction.md), [visual-system.md](visual-system.md), `resources/design-tokens.css`) are adapted from the Data app mode of the Tableau visualization advisor. The copies here are this skill's own. Edit them here, not in the advisor.

**What the user asks for wins over any template default.** If a request contradicts a template (a deck with two charts per slide), follow the request and keep the rest of the template.

## The conversation at a glance

| Step | What the user is asked | Applies to |
|---|---|---|
| 1. Frame and ground | Purpose, audience, decision, how it will be seen, in one message. Which datasource, only if it's ambiguous. | Every new app |
| 2. Template and look | Two questions in one message: which template (or combine, none, or type their own), and which design tokens. | Every new app. A question the user already answered is skipped. |
| 3. Confirm the story | The headline and beats, with a yes. | **Storytelling templates only** |
| 4. Design spec | Nothing. Write the spec, then scaffold. | Every new app |

## When to skip

- **The app already exists.** Read `Resources/.agents/design.md` for its `Template:`, `Design system:`, `Tokens source:`, and `Theme:` lines and keep them. An older `design.md` may still have a `Category:` line; ignore it, since the template carries the tag. Don't re-offer templates unless the user asks to change. A missing `Design system:` line means `none`: don't add tokens unless asked. Changing an existing app's template is a new design pass on that app, run from Step 2, and needs the user's yes before any file changes. Changing only the look (a new theme, new brand values) is a change to `content/src/design-tokens.css`; see [design-system.md](design-system.md).
- **The user only wants to package or publish** an existing app.
- **The user names a template** (by its name or an alias on its `Aliases` line) or says "no template" or "custom design". Skip the template question in Step 2, check the template's data gate in [routing](templates/routing.md) section 3, and say in one line that you skipped it and why. Still do Step 1, the look question in Step 2, Step 3 for a story, and Step 4.
- **The user already gave the look** (brand colors or fonts, a token file, or "use the Tableau look, dark"). Skip the look question in Step 2 and say so in one line.
- **Describing what the app should show is not naming a template.** "Sales by region with a filter" or "so my team can see how we're doing" gets the offer. Treat a request as a described design only when it fixes the layout in detail ("a left nav, three tabs, and a map on the first"). When unsure, ask.
- **There is no datasource to profile**: the user supplies a data file to embed, or has none yet. Profile the file's headers, or proceed from the request and mark everything `assumed`. A request that simply doesn't name its datasource is not this case. Find it first (Step 1).
- **The run is unattended** (scheduled or headless, nobody can reply). Take the best-scoring template, or none, with the Tableau tokens in `both` themes, say so in one line, and continue. In a normal conversation, send the questions and wait: the user being busy is not "nobody there".

## 1. Frame and ground

Collect or infer:

1. **Frame:** purpose, audience, the decision it supports, and how it will be seen (presented live, read alone, or checked regularly).
2. **Ground:** the data and what it can support.

Ask only what the conversation has not already answered, in one message, each question with a suggested answer so "skip" works. Reuse datasources, workbooks, and findings already in play. Don't re-ask.

**Find the datasource.** Use the one the request names. If it names none and more than one could fit, ask which, in one short question. Never choose among other people's datasources, and the list can't tell you which are the user's.

**Profile it** with `list-datasources`, `get-datasource-metadata`, and aggregates from `query-datasource` (how many periods a time field covers, how many distinct values a dimension has, whether a measure has a headline number).

- Keep only fields with `columnClass: "COLUMN"`. Calculated and other fields aren't safe to build on until checked.
- **Never sample rows.** Row-level data can hold personal or sensitive values that don't belong in the conversation.
- If a query is rate limited, retry once after a short pause. Then continue on what you have and say which facts you couldn't check.
- If a field looks sensitive (names, contact details, identifiers, health or pay data), leave it out of your profiling queries and out of the app, and confirm with the user before using it. Grouping or counting by it counts as using it.
- With no datasource, work from the request and mark everything `assumed`.

[Intake and data evidence](intake-and-data.md) covers classifying fields, the question-to-field map, and what to do with a field the user names that the schema doesn't confirm.

## 2. Template and look

Send **one message with two questions**. Read [routing](templates/routing.md) and the tags in [categories](templates/categories.md) first.

**Question 1: the template.**

1. Choose the templates to offer from what Frame and ground found: the goal, how the app will be seen, and what the data can support. Each template carries a category tag, **exploratory** (the viewer drives) or **storytelling** (the author drives), and the tag is one main factor in the choice. There is no separate category question. If the ask could go either way, offer the best template of each tag.
2. Offer the top one to three templates, each with a one-line reason tied to this request and this data that says who drives (the viewer or the author), plus **combine** and **no template**. For `general-dashboard`, name the variant: monitoring, performance, or item.
3. The user may pick a number, **just type a template name** (or an alias), combine several, or decline templates. Record the template once and move on. Don't re-argue a declined suggestion. That template key is what `scaffold-data-app` receives.

| Template | Spec |
|---|---|
| `general-dashboard` | [general-dashboard/template.md](templates/general-dashboard/template.md) |
| `what-if` | [what-if/template.md](templates/what-if/template.md) |
| `briefing-deck` | [briefing-deck/template.md](templates/briefing-deck/template.md) |
| `report` | [report/template.md](templates/report/template.md) |
| `scrollytelling` | [scrollytelling/template.md](templates/scrollytelling/template.md) |

**Question 2: the look.** Ask which design tokens the app should use:

1. **Tableau tokens**, in **light**, **dark**, or **both**. Both follows each viewer's light or dark setting. Suggest this one, in both.
2. **Their own tokens**: they attach a file or give its path (CSS variables, a design-token JSON, or a brand guide).
3. **Describe it**: they say what they want in words and you generate the tokens.

Whichever they choose, the tokens end up as one CSS file in the package, `content/src/design-tokens.css`. [Design system](design-system.md) says how it is built and wired. Record the choice once.

Use the host's structured question tool if it has one, otherwise a short numbered list, in the user's own words for the app. For example:

> **1. Which template fits? (based on 14 monthly periods across 3 regions)**
> 1. **Slide Deck** (you drive): slides you click through, one message each. You have three findings that build to a recommendation. *(Recommended)*
> 2. **General dashboard, performance variant** (viewers drive): key numbers and drill-down people check against goals.
> 3. **No template**: I'll design the layout around what you describe.
>
> Closest one I left out: **What-if**, since nothing here is an input you can change. You can also combine templates, or just type the one you want.
>
> **2. What look should it have?**
> 1. **Tableau tokens**: light, dark, or both (follows each viewer's setting). *(Recommended: both)*
> 2. **Your own**: attach a file (CSS variables, token JSON, or brand guide) or give me its path.
> 3. **Describe it**: tell me in words, for example "deep green and cream, soft corners", and I'll generate the tokens.
>
> Reply with numbers or free text. "Skip" takes the recommended answers.

- If the user already answered one question, ask only the other and say in one line what you skipped (see When to skip).
- Don't paste template specs or the token list. They are for you.
- If the user says "you pick", choose the best template and the Tableau tokens in both themes, say which in one line, and continue.
- Say once that the extension tokens (status, space, ramps, motion) are provisional when the look is the Tableau tokens.
- Don't offer `insight-chart`, `infographic`, or `animated`. If the user names one, say it isn't offered and offer the nearest kept template once.
- A request for a `.pptx`, PDF, or video file can't be met: the output is a Tableau data app. Say that plainly, then offer the nearest template (`briefing-deck` for slides, `report` for a document).

## 3. Confirm the story (storytelling templates only)

For the templates tagged storytelling (`briefing-deck`, `report`, and `scrollytelling`), confirm the insight before building. Follow [Confirm the insight](insight-checkpoint.md): draft the headline and beats, check each against the data, then show the user and get a yes. When templates are combined, run it for the storytelling part.

**Every other template has nothing to ask here.** Go on to Step 4.

## 4. Write the design spec, then build

Follow the selected template's structure. Apply the rest of this skill's guidance too:

- the question-to-field map ([intake-and-data.md](intake-and-data.md))
- audience, role, and information density ([design-data-app.md](design-data-app.md))
- chart selection ([chart-selection.md](chart-selection.md))
- color roles, typography, and number formats ([visual-system.md](visual-system.md), tokens by name)
- filters, actions, and interaction ([layout-and-interaction.md](layout-and-interaction.md))
- accessibility and verification

For the templates that skip Step 3, settle the content here, from the frame and the data, and record anything the user didn't say as an assumption:

- **`general-dashboard`:** the audience, the decisions, two to five questions ranked by the action each answer enables, and the variant. A question the data can't support is reframed, proxied, or dropped, never invented.
- **`what-if`:** the decision and scope, the outcome field with its direction and any goal, which of the four questions are offered (sensitivity, case comparison, goal seek, driver ranking), each lever's range and where the range comes from, each case's levers, and the baseline. For goal seek, also the objective and bounds. Goal seek, sensitivity, and driver ranking stay off unless the decision asks for them. Cover each item under "What the spec records" in the template. Include the two stores (observed and what-if), the derived view, and a source tag on every number (`observed`, `override`, or `calculated`). Don't write what-if results back into a query or the observed store. Record reliability and break-even only when the model or the user supplies them; otherwise mark them unverified. **If no formula or model links the levers to the outcome, stop and ask**: say so and offer to define the model first. That is the one question this step can send, because the model can't be invented.
- **Combined templates:** say what the viewer meets where they join (a deck that ends in a dashboard hands over its filters, selection, or lever starting points).

A template doesn't prescribe chart types, sample insights, token values, page length, or build steps. Those stay with this skill.

**Don't ask the user to confirm the spec.** Say in one line what you are building (the template and variant, and the look), then call `scaffold-data-app({ datappName, template })` with the template key the user chose (see [Pass the template to the scaffold](#pass-the-template-to-the-scaffold)). The only exception is a user who asked to review the design first.

**Do not call `scaffold-data-app` before Steps 1 to 3 are done**, or a skip rule above applied. If a question is still open, go back and ask it.

## Record it

Hold the answers in the conversation until the workspace exists (after Scaffold and finalize). Then write these lines at the top of `Resources/.agents/design.md`, creating it if missing, followed by the rest of the spec (audience, decision, viewing; datasources and fields; what stays and what responds; number sources and model for `what-if`; limits; external origins; assumptions; open items):

```
Template: general-dashboard | what-if | briefing-deck | report | scrollytelling | none
Variant: monitoring | performance | item   (general-dashboard only; omit otherwise)
Combined with: <other templates, or none>
Design system: tableau-default | custom | none
Tokens source: tableau | described | file   (omit when Design system is none)
Theme: light | dark | both                   (omit when Design system is none)
```

| `Design system:` and `Tokens source:` | When | What gets built |
|---|---|---|
| `tableau-default`, `tableau` | The user chose the Tableau tokens, or "you pick" | `design-tokens.css` copied verbatim |
| `custom`, `described` | The user described the look in words | `design-tokens.css` with generated values and the same names |
| `custom`, `file` | The user gave a token file or brand guide | `design-tokens.css` with values mapped from their file and the same names |
| `none` | An app made before this flow | No token file; styled from the user's description |

`Template:` holds one canonical key, never an alias or a category name. When templates are combined, it holds the lead template, the one that sets the shape of the page, and `Combined with:` lists the rest. There is no `Category:` line: the category is a tag the template carries.

`Theme:` is the choice of light, dark, or both. Some templates mention `Ends in explorer: yes`. That is not a separate line: record it as `Combined with: general-dashboard`, with the join named in the spec.

The confirmed story for a storytelling template goes in `Resources/.agents/insight.md`; see [insight-checkpoint.md](insight-checkpoint.md). Follow the `Resources/.agents/README.md` rule: no secrets, no row-level values.

## Pass the template to the scaffold

`scaffold-data-app` takes an optional `template`. Send the key from `Template:` and nothing else:

- **The key only.** Use the canonical key (`briefing-deck`, not "deck" or "slides"; `general-dashboard`, not "dashboard"). Never send a category name (`exploratory`, `storytelling`) or the variant.
- **Combined templates:** send the lead template.
- **`none`:** omit `template`.
- **Only if the tool accepts it.** Send `template` only when the tool's schema lists it and the key is one of its allowed values. If the parameter is missing (the server has templates switched off) or its allowed values don't include the key (an older server), omit it and carry on. Don't ask the user about it and don't change the template.
- **If a call is rejected over `template`:** retry once without it and say so in one line.
- **Every scaffold call.** The first call, the retry after an expired link, the allow-list refresh, and a re-scaffold to add a datasource all send the same `Template:` value. On a later call, read it from `design.md`.
- **Ignore what comes back.** If the result echoes `template` or lists available templates, don't act on it. The offer in Step 2 is made from [routing](templates/routing.md), not from the server.

## Keep the design spec current

`Resources/.agents/design.md` is the app's design spec, and it travels with the app: `package_twbx.py` packs `Resources/.agents/` into the `.twbx`, so whoever edits the app next reads it. The look travels too, as `content/src/design-tokens.css`.

Whenever the app changes, update the spec **in the same turn, before re-packaging**:

- `design.md`: the template lines, the questions, fields, and charts, the controls and state, the datasources, external origins, assumptions, and open items. A change to the look updates `Tokens source:` and `Theme:` too, and edits `design-tokens.css`.
- `insight.md`, when the story changes.
- `spec.md`, when what the app does or who it is for changes.

Before each package, read `design.md` against what `app.js` now does and fix any difference. A change of template is a new design pass (see When to skip).

## Reading order when authoring

For any template other than `none`, read before writing `app.js`:

1. The template's spec.
2. `Resources/.agents/insight.md`, for storytelling: the headline, beats, and limits to build around. Numbers in the app still come from the data.
3. [design-system.md](3-design/design-system.md): the tokens and how to wire them, and the type hierarchy.
4. [chart-selection.md](3-design/chart-selection.md), [chart-design.md](3-design/chart-design.md) (fitting labels, chart text, default interactivity), [layout-and-interaction.md](3-design/layout-and-interaction.md), and [visual-system.md](visual-system.md).
5. [data-binding.md](data-binding.md): how to structure `app.js` and its state.
6. [author-app.md](4-build/author-app.md): the workflow, sandbox rules, and publish gate.
7. [verify-app.md](4-build/verify-app.md): how the app is rendered and checked before packaging. Write the code so it passes.

[design-data-app.md](3-design/design-data-app.md) still applies for its principles (message first, honest encodings, integrity, verify). Where it differs from a template spec, [chart-selection.md](3-design/chart-selection.md), or the tokens, those win. For `none`, follow design-data-app.md and author-app.md, and still wire the tokens unless `Design system:` is `none`.
