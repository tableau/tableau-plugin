---
name: scrollytelling
label: Scrollytelling
description: >-
  A story read at the reader's own pace: as they scroll through 3–6 short
  steps, one sticky chart changes to prove each claim (new marks, a highlight,
  an annotation, a re-sort, a zoom). Text beside the chart, cards over a
  full-frame chart, or a plain page on small screens. Made for readers alone
  who won't be walked through slides. The author drives.
category: storytelling
drives: author
seen_as: [read-alone]
signals:
  strong: [explain, engage, headline-and-beats]
  against: [react-now, look-up-items, try-a-change, reach-a-target, many-fields-no-headline]
variants: {}
aliases: [scrollytelling, scrolly, scroller, "scroll story", "sticky chart", "scroll through", "story that unfolds", "explain step by step to readers", "graphic sequence", "animated transition", "pan and zoom"]
data_gate: A headline with 3–6 beats that one shared view, or a set of same-size views, can show in turn.
fallback: Suggest briefing-deck if it will be presented live, or report if readers need the reasoning and random access.
inputs: [headline, beats, limits, technique, layout, step-states]
combines_with: [general-dashboard, what-if, report, briefing-deck]
build_cost: 4
---

# Scrollytelling

Scroll down and the chart changes with each step. The insight, the narrative, and the evidence work as in the other storytelling templates. This file sets the vehicle: the technique (what scrolling does to the chart), the layout, the steps, and the scrolly stage, a shell shipped in [resources/](resources/).

Terms used here, and in the spec:

| Term | Meaning |
|---|---|
| **Scroller** | One scrollytelling element: a graphic and the steps that drive it. A story app is one scroller; a report can hold one or two as passages |
| **Graphic** | The sticky view the steps change. Usually one chart |
| **Step** | One text block that carries one beat, and the graphic state that proves it |
| **Trigger line** | A horizontal line across the middle of the scroll container (50% down by default). The step whose box holds it is the **active step** |
| **Step progress** | 0 to 1 through the active step, only for scroll-controlled steps |
| **Scroll container** | The one element that scrolls: the story itself, or the report around a passage |

## Inputs to confirm

Run [confirm-story.md](../confirm-story.md) in Phase 2b: the headline, 3–6 beats (each beat becomes a step), and what the data doesn't show (the closing step). Ask these with it, each with a suggested answer, in the same message:

1. **Why scroll.** One sentence: what change should the reader watch happen? If nothing changes from step to step, or readers need to jump around, compare states side by side, or know the length up front, say so once and offer the `fallback`.
2. **Technique.** Suggest one from Choosing a technique (below), in the user's words ("the chart builds up as you scroll", "the same bars re-sort and regroup"). The user doesn't need the term.
3. **Layout.** Suggest the technique's preset: text beside the chart (`partial`, and which side), or the chart filling the frame with text cards over it (`full`). Say that small or short panes switch on their own (Layouts).
4. **Step states.** For each beat, draft the state the graphic needs (what is shown, highlighted, annotated, at what scale), all on the one shared view, so the user confirms the steps against one chart.

An unattended run takes the suggestions and records them under `## Assumptions`.

## Purpose

- **Goal.** Explain a multi-step argument to people reading alone, at their own pace.
- **Task.** Scroll through beats while one view changes to prove each claim.
- **Audience.** Readers alone, online, who won't be walked through slides.

## Layout or structure

| Part | Job |
|---|---|
| Header | Title (the answer, as a sentence), dek (scope), byline (datasource, as-of) |
| Hint | "Scroll to begin ↓", gone after the first scroll |
| Graphic | The one view, sticky while the steps scroll; its state comes from the active step |
| Steps | 3–6 steps, one claim each, and a closing step that states the limits |
| After | What follows the last step: the recommendation, the method, or an explorer (Combining). At least one full screen tall, so the story never ends on a blank screen as the graphic scrolls away |
| Provenance | Datasource name and as-of time, under the graphic and at the end |
| Skip menu | Keyboard only: skip to the end, or jump to a step (Primary interaction) |

### Scrolly-atoms

Describe every scroller by these eight properties (Oesch, Renner & Roth, *Scrolling into the Newsroom*, 2022). A technique (below) is a preset of them; the spec records the technique and only the atoms that differ from it.

| Atom | Values |
|---|---|
| Layout of the graphic | `full` (fills the frame; text cards float over it) · `partial` (beside the text, on the `left` or `right`) · `inline` (in the text flow) |
| How the graphic moves on scroll | fixed (sticky) · vertical · horizontal · any |
| How the text moves on scroll | fixed · vertical · horizontal · any |
| Text–graphic relation | one-to-one · one-to-many (several steps per state) · many-to-one (several states per step) · none |
| Type of graphic | static (a chart, a map, an image) · moving (an animation or a video) |
| Transition | **swap** (replaced by the next graphic) · **transform** (the marks change into the next state) · **highlight** (parts stand out, the rest recede) · **play** (an animation runs) |
| Animation | fade · morph · move, resize or rotate · pan and zoom · movie |
| Control | **duration** (the step change triggers it, then it runs for a set time) · **scroll** (the reader scrubs it back and forth with the scroll) |

### Techniques

| Technique | What scrolling does | Preset: layout · transition · animation · control · relation | Offer |
|---|---|---|---|
| **Graphic sequence** | Each step brings a new graphic of the same size, faded in over the last | full · swap · fade · duration · 1:1 | Yes. The cheapest build |
| **Animated transition** | The same marks move into each step's state | partial · transform · morph · duration · 1:1 | Yes. The usual fit for a data app |
| **Pan and zoom** | Scrolling moves a camera across one large graphic: a map, a big scatter, a long timeline | full · transform · pan and zoom · scroll · one-to-many | Yes. Use `data-lane="off"` for a map that fills the frame |
| **Show-and-play** | An animation plays while it's in view and stops when the reader scrolls away | inline · play · movie · duration · any | Yes, as an aside inside another story or a report |
| *Moviescroller* | Scrolling scrubs a video or a 3D camera path | any · play · movie · scroll · one-to-many | No. It needs video or 3D assets a data app doesn't have. Offer animated transition or pan and zoom |

Parallax (layers moving at different speeds) is a pan-and-zoom effect. It's decoration: leave it out unless it carries evidence, and never under reduced motion.

### What a step can change

Each step changes the graphic in one of these ways, named by its transition:

| Transition | Changes |
|---|---|
| **highlight** | Highlight a mark or a group and dim the rest; add an annotation or a reference line; label a value |
| **transform** | Reveal new marks or a series; filter to a subset; rescale or zoom the axis; re-sort; regroup units; add a dimension (a beeswarm spreads into a scatter, then connects into a time path); switch the chart type; draw a path; move the camera |
| **swap** | Replace the graphic with the next one, the same size |
| **play** | Start or stop an animation |

**Each step records its whole state**: the view, which marks are shown, the encoding, the domain or camera, the highlight set, the annotations, and the description. Never a change from the step before. Then fast scrolling, scrolling back up, and jumping to a step all land on the right picture.

### Choosing a technique

| The story or data | Technique |
|---|---|
| Discrete claims, each a different chart or highlight, all the same size | Graphic sequence |
| The same marks change encoding, grouping, sort, filter, or chart type | Animated transition |
| A build-up: a dimension or a series added at each step | Animated transition, duration. Scroll control only if the build is continuous (a line drawing itself over time) |
| A map, or one large canvas with regions of interest | Pan and zoom |
| A looping change over time, as an aside in a longer story or a report | Show-and-play |
| Readers need random access, a side-by-side comparison, or a known length | Not this template: `briefing-deck` or `report` |
| A static annotated chart or small multiples says it all | Not this template |

Mix highlight steps into any technique. Keep one technique per scroller.

### Layouts

The author picks `partial` or `full`. The shell then fits the layout to the scroll container's size, never the window's, so it follows the Tableau zone:

| Container | Layout |
|---|---|
| Width ≥ 900 px | The spec's layout. `partial`: the text column (38%) beside the graphic, on `data-side`. `full`: the graphic fills the frame; the step cards scroll over it in a lane on `data-side`, and the plot stays clear of the lane |
| Width < 900 px | `partial` becomes `full`. The plot keeps to the top 58%, and the cards scroll through the bottom 42%; the trigger line moves down to 78% so the active card rests in that lane, below the chart |
| Height < 480 px (this also catches 400% zoom), or the reader picks **Read as a page** | `inline`: no sticky graphic. Each step shows its own figure of its state, then its text, as a plain page |

## Primary interaction

**Scroll is the only way through the story.** There are no previous or next buttons, and no step or slide controls. This overrides the Stepped rule in [layout-and-interaction.md](../../../3-design/layout-and-interaction.md), Navigation, for this template only: a scrollytelling app moves by scrolling, and the keyboard scrolls it.

- **Wheel, trackpad, and touch** scroll natively. Nothing intercepts them: no scroll snapping, no scroll-jacking, no horizontal hijacking.
- **Keyboard.** The scroll container is a focusable region (`tabindex="0"`, `role="region"`, `aria-label="Story: <title>"`). Once it has focus, the native keys work: Space and Shift+Space, Page Up and Page Down, the arrow keys, Home and End. Each step is about 0.85 of the container's height, so one Space or Page Down moves about one step. Add no key bindings of your own.
- **Skip menu.** The first tab stop is a menu that shows only while it has keyboard focus: "Skip to the end of the story", then one link per step, then **Read as a page**. It is a skip link, not navigation chrome.
- **Focus follows the story.** Focus moving into a step (its "View data" toggle, a link) makes it the active step. The sticky graphic and the cards never cover the focused element (WCAG 2.4.11).
- **Screen readers** move through steps by heading. Each step's text carries its claim and its number on its own, because a screen reader's virtual cursor may not scroll the container. A polite live region announces "Step 3 of 5: <step label>" after the reader stops, and nothing on load.
- **Reduced motion.** State changes are instant (a crossfade of at most 150 ms is allowed; WCAG 2.3.3 exempts opacity), the camera jumps, scroll-controlled steps snap to their end states, and show-and-play doesn't autoplay. The layout stays the same.
- **Read as a page** turns the story into the inline layout and back. It's in the tools row at the top and in the skip menu.

## Typography

The story sets its own scale on the `.scrolly` root, in [scrolly-steps.css](resources/scrolly-steps.css). This section is layer 2 ([design-system.md](../../../3-design/design-system.md), Style layers): it sets sizes, leading, and spacing; families and colors come from the tokens. Sizes are screen px.

| Role | Variable | Size | Leading | Used for |
|---|---|---|---|---|
| Title | `--type-title` | 2.25 × body (1.75 × on a narrow pane) | 1.1, tracking −0.015em | The story title: the answer |
| Dek | `--type-dek` | 1.25 × body | 1.3 | One line of scope under the title |
| Heading | `--type-heading` | 1.25 × body | 1.25 | A step's heading: the beat, as a sentence |
| Body | `--type-body` | 16px, or `--da-text-body` if larger | 1.5 | Step text |
| Label | `--type-label` | 0.8125 × body | 1.2 | Chart labels |
| Meta | `--type-meta` | 0.75 × body | 1.3 | Byline, source, "View data", axis ticks |
| Floor | `--type-floor` | 11px | | |

**Density budget.** A step is read while the chart is in view, so keep it short:

| Element | Budget |
|---|---|
| Step heading | 2 lines, about 60 characters (`data-max-lines="2"`) |
| Step text | 1–2 sentences, 40 words at most |
| Title | 2 lines |
| Steps | 3–6, plus the closing step |

Over budget, split the step or cut it. Never shrink the type.

## Shell: the scrolly stage

The scrolly stage is this template's **shell** ([design-system.md](../../../3-design/design-system.md), Style layers): the scroll container, the sticky mechanics, the layouts, the skip menu, the reader switch, the hint, and the live region. Use it as shipped; change it only when the user explicitly asks, or through the `--scrolly-*` knobs the spec asks for. The header, the steps, the graphic's content, and what follows the steps are content: they follow the tokens and the Typography section above.

In Phase 4, copy the scripts and stylesheets into `content/src/` next to `design-tokens.css`, and merge the markup into the scaffolded `content/index.html` (prefix the paths with `src/`, as the scaffold does):

| File | What it holds |
|---|---|
| [scrolly-stage.html](resources/scrolly-stage.html) | The page: stylesheet order, the story root, the scroll container, the tools row, the header, the graphic, one example step per transition, and the after section. Its comment lists every attribute, and the passage markup for a report |
| [scrolly-stage.css](resources/scrolly-stage.css) | Shell: the scroll container, sticky, the three layouts, the card lane, the skip menu, the hint. `--scrolly-*` are its knobs |
| [scrolly-steps.css](resources/scrolly-steps.css) | Content: the type role variables on `.scrolly`, the header, the step text, the "View data" table, the after section |
| [scrolly-stage.js](resources/scrolly-stage.js) | A classic script that exposes `ScrollyStage`. It finds the active step, fits the layout to the container, builds the skip menu, the live region, the graphic's description, and one inline figure per step, and runs show-and-play. It doesn't query data, draw charts, or call Tableau |

The story root in `scrolly-stage.html` carries `data-shell` and `data-shell-content=".scrolly-header, .scrolly-step, .scrolly-graphic, .scrolly-after"`, which tell the preview check what is content. Keep both attributes when you merge the markup.

Copy the files; don't rewrite them. Write the header, the steps, and the after section in the HTML, and set the root's attributes from the spec. Load order: Extensions API, `scrolly-stage.js`, then `app.js`. In `app.js`, mount the story and draw from the active step:

```js
const story = ScrollyStage.mount(document.getElementById('story'));
const chart = createChart(story.graphic);   // set up once; draw() redraws from a state
let data = null;                            // every step's data, queried once, up front

function draw(animate) {
  if (!data) return;
  if (story.layout === 'inline') {          // a page: one figure per step, each in its own state
    story.inlineSlots().forEach((slot, i) => chart.renderInto(slot, STEPS[i].state, data));
  } else {
    chart.render(STEPS[story.index].state, data, { animate: animate && !story.reducedMotion });
  }
}
story.root.addEventListener('scrolly:step', (e) => draw(e.detail.reason === 'scroll'));
story.root.addEventListener('scrolly:layout', () => draw(false));
story.root.addEventListener('scrolly:resize', () => { chart.resize(story.graphicBox()); draw(false); });
story.root.addEventListener('scrolly:progress', (e) => chart.scrub(STEPS[e.detail.index].state, e.detail.progress));

// Classic script: no top-level await.
tableau.extensions.initializeAsync().then(loadAll).then((d) => { data = d; draw(false); });
```

What the stage does:

| Behavior | How it works |
|---|---|
| **Scroll container** | A standalone story fills the extension frame (`position: fixed; inset: 0`) and `.scrolly-scroller` is the page's only scroller. A passage (`data-mode="passage"`) uses the scroll container around it |
| **Active step** | On a passive, frame-throttled scroll listener on the scroll container, the shell finds the step whose box holds the trigger line. It is derived from geometry every time, so a fast flick, a scroll back up, or a jump lands on the right step. It never uses an IntersectionObserver on the implicit root: inside Tableau's cross-origin extension frame, `rootMargin` is ignored there and offsets break silently |
| **Sizes in px** | A ResizeObserver on the scroll container sets `--scrolly-h` to its height in px. The sticky graphic is that tall, and each step is 0.85 of it. Never `vh`: the Tableau zone, not the browser window, sets the height. The first step's center reaches the trigger line just as the graphic sticks. The plot box centers a chart shorter than itself |
| **Layout fit** | From the container's width and height on every resize (Layouts). `data-active-layout` and `data-fit` on the root say which applies. A switch keeps the reader on the step they were on |
| **Events** | On `story.root`: `scrolly:step` `{index, previous, direction, reason, step}` (reason: `load`, `scroll`, `focus`, `link`, `resize`, `layout`, `api`); `scrolly:progress` `{index, progress}` (scroll control only, never under reduced motion); `scrolly:layout` `{layout, previous, fit, reason}`; `scrolly:resize` `{width, height, graphic}`; `scrolly:play` `{element, playing}`; `scrolly:motion` `{reduced}` |
| **API** | `story.goTo(i or id, reason, {smooth, focus})` · `refresh()` after adding or renaming steps · `setReaderMode(on)` · `graphicBox()` (the plot area in px, clear of the card lane) · `inlineSlots()` · `story.index`, `progress`, `layout`, `fit`, `reducedMotion`, `graphic`, `steps` |
| **Skip menu** | Built from the step headings (or `data-label`). Visually hidden until it has keyboard focus |
| **Live region** | One polite `role="status"`, debounced 600 ms. `data-announce="off"` on the root turns it off |
| **Graphic description** | The graphic's `aria-describedby` points to hidden text the shell fills from the active step's `data-describe` |
| **Inline figures** | One `.scrolly-inline-body` per step, tagged `data-tableau-view="<graphic view>-<step id>"`, drawn only in the inline layout. The hidden half of the layout carries `data-layout-check="off"`, so the preview check skips it |
| **Show-and-play** | Any element with `data-autoplay` plays while half of it is in view and pauses when it leaves. A `<video>` is muted and gets `controls` under reduced motion; anything else gets `scrolly:play` and the app starts or stops it |
| **Deep links** | `#<step id>` opens the story on that step (outside Tableau; useful for review) |

Build notes:

- **Query once, draw many.** Run every step's query when the app loads. Scrolling never fires a query, so a step never waits on data.
- **Draw to the chart's natural height, centered.** The plot box is as tall as the frame. Don't stretch a short chart to fill it: give rows, bars, and marks their natural size (chart-design.md, the row heights), up to the box, and the box centers the drawing vertically, level with the trigger line where the active step passes. Fill the box only for a chart that needs the room (a map, a scatter, a long series).
- **Separate setup from draw.** Size the chart from `graphicBox()` (or the slot's `clientWidth` and `clientHeight` inline), and redraw on `scrolly:resize` and after `document.fonts.ready`. Read chart text sizes from the role variables on `.scrolly` ([chart-design.md](../../../3-design/chart-design.md)).
- **Animate only on scroll.** Animate a transition when `reason` is `scroll` and motion is allowed, with `transform` and `opacity` only, in `--da-dur-base` to `--da-dur-slow`. A transition never blocks the next step: a new step cancels the running one and draws its own state.
- **Chart marks stay focusable** with tooltips ([chart-design.md](../../../3-design/chart-design.md), Default interactivity). In the `full` layout the step cards don't take pointer events between cards, so the chart stays hoverable.
- **One story per page.** Never nest a scroller, and never put a fixed-height dashboard inside the steps.
- **No dependencies.** No Scrollama, GSAP, or ScrollMagic: the stage does their job, and a JavaScript pin conflicts with CSS sticky. The extension sandbox restricts the network, so inline everything.
- **Fonts come from Tableau.** The shell uses Benton Sans (`--scrolly-font-ui`); the content uses the token families. Don't bundle or link either ([design-system.md](../../../3-design/design-system.md), Fonts).

## Spec sections

Add two sections to `DESIGN.md`.

`## Scroller` records the technique, the atoms that differ from its preset, the root attributes (`data-technique`, `data-layout`, `data-side`, `data-control`, `data-lane`, and `data-offset` if not 0.5), the "why scroll" sentence, and what follows the last step (Combining).

`## Steps` records, for each step:

| Field | Holds |
|---|---|
| `id` | Stable; used by deep links, the skip menu, and inline view ids |
| Beat | The claim, from the Story section |
| Heading and text | Within the density budget. Text that turns on a number is filled from the data |
| Transition | `highlight`, `transform`, `swap`, or `play` |
| State | The whole state: view, marks shown, encoding, domain or camera, highlight set, annotations |
| Description | `data-describe`: what the graphic shows at this step, at the level of trends and figures |
| View data | The query whose result fills the step's "View data" table |

**Checks** ([verify-spec.md](../../../3-design/verify-spec.md)):

- [ ] A "why scroll" sentence, and a technique from Techniques (not moviescroller).
- [ ] 3–6 steps, one per beat, plus a closing step that states what the data doesn't show.
- [ ] Every step changes the graphic, and its text says what changed.
- [ ] Every step records a whole state the shared view can show; a graphic sequence's graphics are all the same size.
- [ ] Every step has a stable `id`, a description, and text within the budget.

## Practices for this template

- One claim per step. The heading states it; the text gives the number.
- Text and graphic stay in sync: the graphic never shows a state its step doesn't describe, and every step changes something the text names.
- Keep it short. A few steps and then the reader is out; long scrollers disorient readers and tire them.
- Scroll stays native. No scroll snapping, no wheel or touch interception, no change of scroll speed or direction.
- Motion only where it carries evidence: marks moving to show they are the same marks, or a camera moving to show where something is. No looping motion, and no parallax for decoration.
- Overlay cards are opaque, never text set straight on the chart.
- No hover-only information. A value the claim needs is in the text or an annotation.
- Figures and anything that turns on a number come from the data, not typed in.
- Confirm the headline and the beats against aggregates before handing off.
- Typical failures: animation for its own sake; text and chart out of sync; a step that changes nothing; too many steps; text over the budget.

## Verify

App checks for [verify-app.md](../../../4-build/verify-app.md), Template. Run the preview at three sizes: `--size 1400x900 --size 700x900 --size 1400x420`. The wide size shows the spec's layout, the narrow one `full` with cards, and the short one `inline`, with every step's state drawn at once. The preview forces reduced motion, which the stage supports without changing the layout.

- [ ] **The layout fits each size**: the spec's layout at 1400×900, `full` at 700×900, `inline` at 1400×420. *Look at the screenshots.*
- [ ] **Every step's state is drawn** in the 1400×420 screenshot, each figure matching its step's text. *Look.*
- [ ] **No previous or next controls.** The scroll container has `tabindex="0"`, `role="region"`, and an `aria-label`; every step has an `id` and a heading. *Grep.*
- [ ] **Every step is within the density budget** and has a `data-describe`. *Report (budget), read.*
- [ ] **Motion is gated.** Transitions run only inside `@media (prefers-reduced-motion: no-preference)` or behind `story.reducedMotion`. *Grep.*
- [ ] **The shell is as shipped**: the four files match `resources/`. *Diff.*

After publishing, in Tableau (Desktop and the web), at the dashboard's real size:

- [ ] The wheel and the trackpad scroll the story without a click first, and each step changes the chart.
- [ ] A fast flick to the end and back lands on the last and the first step.
- [ ] Tab reaches the skip menu, then the story; Space moves about one step.
- [ ] Resizing the window (or the zone, in Desktop) keeps the reader on their step.
- [ ] What happens at the end of the story: say whether the dashboard scrolls on, and whether that is what the spec wants.

## Tricky builds

- **The extension frame is the viewport.** Tableau puts the app in a cross-origin iframe the size of its zone. Everything sizes from the scroll container, and the step finder reads geometry inside the frame, so it works whatever the zone. Test at the dashboard's real size: a zone under 480 px tall reads as a page.
- **Scroll at the end of the story.** When the reader reaches the end, the browser may hand the scroll to the dashboard around the zone if the dashboard itself scrolls. Prefer a dashboard sized so the story's zone is the only thing that scrolls.
- **Keys need focus in the frame.** The wheel works under the pointer, but the keys only reach the story once focus is inside the extension. The scroll container is focusable for that reason; the hint says "Scroll".
- **Pan and zoom without tiles.** There is no tile server in the sandbox. Draw the map from the data's latitude and longitude, or from a bundled shape file, as SVG or canvas, and move the camera with a `transform`.
- **Many marks.** A unit chart with thousands of units draws on canvas, and the shell still drives it.
- **Moviescroller.** Not offered. If the user brings a video, show-and-play can loop it as an aside.
- **Native workbook.** A Tableau story with story points can approximate the vehicle when a data app isn't required; say so when that's enough.

## When to choose it

| Choose | When |
|---|---|
| This template | A multi-step argument for readers alone, where watching the chart change helps |
| `briefing-deck` instead | Presented live, or readers need to jump between states |
| `report` instead | Readers need long reasoning, a method section, and random access. A report can hold one or two scroll passages |
| An exploratory template instead | Viewers need to filter or try a change |

## What stays and what responds

| Stays (author) | Responds (viewer) |
|---|---|
| Each step's claim and state, their order, the technique and layout | The active step (scroll position), the layout the pane fits, read as a page |
| The insight and the closing limits | "View data" open or closed |

The active step is UI-only state ([data-binding.md](../../../4-build/data-binding.md)): it isn't saved to the workbook, and the story opens on the first step.

## Combining

Name the overall shape in the spec (Segel & Heer, *Narrative Visualization*, 2010): a **martini glass** (the guided steps, then the reader explores), an **interactive slideshow** (light interaction inside a step), or a **drill-down** (the reader picks an item from an overview).

| Combination | How |
|---|---|
| Ends in `general-dashboard` or `what-if` (martini glass) | The explorer is the last screen in `.scrolly-after`, at a fixed height of `var(--scrolly-h)`, or it sits in its own dashboard zone. The last step's state (its filters, highlight, or lever value) is the explorer's starting point. Record `Ends in explorer: yes` and the handoff |
| Inside a `report` (scroll passage) | `<section class="scrolly" data-mode="passage">` with `.scrolly-body` only: no scroller, header, hint, or tools of its own. The report scrolls it, and it is sticky within its section. Its graphic takes the report's figure number, Note, and Source. One or two per report |
| Leads, with report parts after it | The method, footnotes, and references follow the closing step in `.scrolly-after`, styled by the report's rules. `Combined with: report` |
| A `what-if` lever inside a step (interactive slideshow) | The control lives in that step's card and never captures the wheel. Its value resets when the reader leaves the step, unless the spec carries it on |
| `briefing-deck` | A conversion, not a join: each step becomes a slide (`id` to `id`, heading to title, text to the talk track, state to the slide's chart) |
