---
name: briefing-deck
label: Slide Deck
description: >-
  Slides clicked through one at a time, each with one message and the one chart
  that proves it, building to a recommendation. Made to be presented live to
  get a decision. The author drives; the viewer only advances.
category: storytelling
drives: author
seen_as: [presented-live]
signals:
  strong: [decide-in-a-meeting, persuade, headline-and-beats]
  partial: [document-evidence]
  against: [react-now, look-up-items, try-a-change, reach-a-target, many-fields-no-headline]
variants: {}
aliases: [slide deck, slide show, slides, deck, presentation, present, briefing, briefing deck, walk through, talk track, "for the meeting"]
data_gate: At least three findings that can build to a recommendation.
fallback: Suggest report if two findings hold; otherwise settle the insight first.
inputs: [headline, beats, limits]
combines_with: [general-dashboard, what-if]
build_cost: 3
---

# Slide Deck

Slides clicked through, one message each, presented live. The insight, the narrative, and the evidence work as in the other storytelling templates. This file sets the vehicle: the shell (the deck stage around the slides), the slide layouts, and the slide transitions. Show the user "Slide Deck"; the key stays `briefing-deck`.

## Inputs to confirm

Run [confirm-story.md](../confirm-story.md) in Phase 2b: the headline, 3–5 beats (each beat becomes a slide), and what the data doesn't show (the closing slide).

## Purpose

- **Goal.** Persuade or reach a decision in a meeting.
- **Task.** Walk the audience through findings in a fixed order that builds to a recommendation.
- **Audience.** People in a live session who will act, or readers who want the argument in order.

## Layout or structure

A deck stage that shows slides one at a time, and slides built from a small set of layouts.

| Part | Job |
|---|---|
| Stage | The current slide, a 1920×1080 canvas scaled as a whole |
| Views | Presentation, Slide, and Grid, switched from the menu |
| Menu | Top-right button or right-click on any slide: the view, and Show speaker notes (Slide and Grid views) |
| Nav | Previous, next, and the position (`4 / 10`), bottom center |
| Slide title | The slide's point, as a sentence |
| Slide pieces | The view that proves it: usually one chart, sometimes a text blurb or an image |
| Slide takeaway | Optional "so what", filled from the data |
| Speaker notes | Drafted for every slide: a short talk track, then an `Additional info:` paragraph with context the slide leaves out. The author edits them in authoring mode; viewers read them |
| Sections | Groups of slides, shown in the Slide view rail and the Grid view |
| Appendix | Optional drill slides after the argument, in their own section |
| Provenance | Datasource name and as-of time (`.slide-source`) |

The first slide states the answer (the headline). The last slide states the recommendation and what the data does not show.

## Primary interaction

Step with the nav buttons, the keyboard, or a thumbnail. Navigation never depends on scrolling. Drafted notes for the presenter. Filters only when a slide truly needs one; otherwise the author fixes the scope.

## Shell: the deck stage

The deck stage is this template's **shell** ([design-system.md](../../../3-design/design-system.md), Style layers): the frame around the slides, with its views, menu, nav, rail, grid, zoom, and notes. It is not content. Use it as shipped, with its own interface font and look; change it only when the user explicitly asks, or through the `--deck-*` knobs the spec asks for. Everything on the slides, and every chart tooltip, is content and follows the tokens and the Typography section below.

The shell is the files in [resources/](resources/), except `slide-layouts.css`, which styles the content. In Phase 4, copy the scripts and stylesheets into `content/src/` next to `design-tokens.css`, and merge the markup into the scaffolded `content/index.html` (prefix the paths with `src/`, as the scaffold does):

| File | What it holds |
|---|---|
| [deck-stage.html](resources/deck-stage.html) | The page: stylesheet order, the deck root, the shell controls (menu, nav, zoom, notes, hint), and one example slide per layout |
| [deck-stage.css](resources/deck-stage.css) | Shell: the views, the overlays, the rail and the grid. `--deck-*` are its knobs |
| [slide-layouts.css](resources/slide-layouts.css) | Content: the slide canvas, the layouts below, and the type role variables on `.deck` |
| [deck-stage.js](resources/deck-stage.js) | A classic script that exposes `DeckStage`. It wires the shell controls, builds thumbnails and sections, and scales the stage, publishing the scale as `--deck-scale` on `.deck`. It doesn't call Tableau |
| [deck-tableau.js](resources/deck-tableau.js) | A classic script that exposes `DeckTableau`. It loads speaker notes from the workbook settings, makes them editable in authoring mode, and saves edits back |

The deck root in `deck-stage.html` carries `data-shell` and `data-shell-content=".slide"`, which tell the preview check that everything outside the slides is the shell. Keep both attributes when you merge the markup.

Copy the files; don't rewrite them. Edit only the slides in the HTML, and tune the `--deck-*` knobs if the spec asks for it. Load order: Extensions API, `deck-stage.js`, `deck-tableau.js`, then `app.js`. In `app.js`, mount the deck and render first, then initialize the Extensions API and connect the deck:

```js
const deck = DeckStage.mount(document.getElementById('deck'));
const rendered = new Set();
async function ensure(i) {
  if (rendered.has(i)) return;
  rendered.add(i);
  await renderSlide(i);            // query and draw this slide's pieces
  deck.refreshThumbnails(i);       // copy the drawn slide into its thumbnail
}
deck.root.addEventListener('deck:change', (e) => { ensure(e.detail.index); ensure(e.detail.index + 1); });
deck.root.addEventListener('deck:view', (e) => { if (e.detail.view !== 'presentation') deck.slides.forEach((_, i) => ensure(i)); });
ensure(deck.index); ensure(deck.index + 1);

// Classic script: no top-level await. Speaker notes: workbook settings, editable when authoring.
tableau.extensions.initializeAsync().then(() => DeckTableau.connect(deck));
```

What the stage does:

| Behavior | How it works |
|---|---|
| **Menu** | A hamburger button at the top right opens a menu: Presentation view, Slide view, Grid view (one of the three), and Show speaker notes (on or off; off and disabled in Presentation view). Right-clicking any slide, in any view, opens the same menu at the pointer. Arrow keys move through it, and Escape closes it and returns focus to the button |
| **Presentation view** | The slide fills the frame at 16:9, letterboxed in black (`--deck-letterbox`), as on a projector. The nav sits over the bottom center: back, `4 / 10`, forward |
| **Slide view** | Presentation view plus a left rail of thumbnails, grouped under their section names, each with its slide number. Clicking a thumbnail presents that slide |
| **Grid view** | Every slide, laid out left to right and wrapping, one band per section. The zoom control (−, %, +), the `+` and `−` keys, step through preset sizes; Ctrl/⌘+scroll or a trackpad pinch resizes smoothly, in proportion to the scroll. Click selects a slide; double-click or Enter presents it |
| **Speaker notes** | Never shown on the slide in Presentation view, which is what the audience sees: the menu item and N are greyed out there. The on/off choice is kept, so notes come back on switching to Slide or Grid view. When shown, they sit under the slide (Slide view) or under every slide (Grid view). Notes start from each slide's `<aside class="slide-notes">` and are saved by slide `id` in the workbook settings (key `deck-notes`, JSON `{slideId: text}`). **Authoring mode** (Desktop, or Edit on Cloud/Server): the fields are editable, each edit fires `deck:notes`, and `deck-tableau.js` saves it to the settings after a short pause, with a status at the bottom left. **Viewing mode:** read-only text; empty notes take no space in Grid view, and the menu item is hidden when no slide has notes |
| **Idle fade** | The menu button and the nav fade out after 2.5 s without pointer movement, and come back on movement. Keyboard focus or an open menu keeps them visible. The cursor hides in an idle Presentation view |
| **Active slide** | One index, shared by every view: the slide presented, or the slide selected in the grid. It is marked in the rail and the grid, and announced through a live region. `deck:change` fires with `{index, previous, reason, slide}` |
| **Keyboard** | ←/→, PgUp/PgDn, and Space step; Home/End jump to the ends; R resets to the first slide; N shows or hides speaker notes (not in Presentation view). Keys are ignored while typing in notes or a control. A short hint shows on load and when R is pressed, and the menu lists the keys |
| **Slide viewport** | Each slide is authored at 1920×1080 in canvas px and scaled as a whole with `transform: scale()`, fit to the frame and centered. It never reflows per device. A `ResizeObserver` refits when the Tableau zone, the rail, or the notes panel changes size |

Build notes:

- **Fonts come from Tableau.** The shell uses Benton Sans (`--deck-font-ui`), Tableau's UI font. The content (slides and chart tooltips) uses the families from the tokens, never the shell's. The Extensions API (v1.9+) loads both during `initializeAsync()`, so don't bundle or link them. Outside Tableau, the system font shows. After initialization, call `deck.refreshThumbnails()` once `document.fonts.ready` resolves, so the thumbnails pick up the loaded fonts.
- **Size charts in canvas px.** Read `clientWidth` and `clientHeight` of the `.piece-body` (unscaled). `getBoundingClientRect()` returns the scaled size. Read chart text sizes from the slide's role variables (`--type-label`, `--type-meta`, with `getComputedStyle` on the `.piece-body`), so chart text sits on the slide's ladder. Fit the labels to the piece before drawing ([chart-design.md](../../../3-design/chart-design.md)).
- **Chart tooltips go outside the stage.** They follow [chart-design.md](../../../3-design/chart-design.md), Chart tooltip. Append them to the `.deck` root with fixed positioning from `clientX` and `clientY`; inside the stage they would be scaled with the slide. There they sit in the shell's DOM, so set their family from the tokens and their sizes from the role variables × `--deck-scale` (for example `calc(var(--type-meta) * var(--deck-scale))`, at least 12px).
- **Thumbnails are copies.** Call `deck.refreshThumbnails(i)` after a slide draws. Canvas pixels are copied; HTML ids are stripped from copies, so `getElementById` finds the real slide.
- **Give every slide a stable `id`.** Notes are saved by slide `id`, so they stay with their slide when slides are reordered. Renaming an `id` drops its saved notes.
- **The workbook keeps notes only when saved.** `saveAsync()` writes them into the workbook, and the author still has to save (or publish) the workbook. Editing on the web needs the author's Web Edit and Save permissions. Settings live in the `.twb`, so keep notes to talking points.
- **Render every slide for the overviews.** Grid and Slide views show every slide, so render the remaining slides when either view opens (the snippet above does this).

## Slide layouts

Each slide is one `<section class="slide …">` with one layout class. Pieces are `<figure class="piece piece-chart|piece-text|piece-image">` with an optional `.piece-title`, a `.piece-body` (the chart mounts here), and an optional `.piece-caption`. Every layout keeps the same padding to the slide edge (100 canvas px) and the same gaps.

| Layout | Class | Header | Pieces |
|---|---|---|---|
| **Title** | `layout-title` | Title, required. Subtext optional. Left (default) or `data-align="center"` | None |
| **Subtitle** | `layout-subtitle` | Optional eyebrow (`Part 2`), subtitle required, subtext optional. Left or centered | None. Opens a section |
| **Top header and columns** | `layout-top-columns` | Title and subtext at the top left, both optional | Left to right, wrapping into rows |
| **Top header and rows** | `layout-top-rows` | Title and subtext at the top left, both optional | Top to bottom, wrapping into columns |
| **Left header and rows** | `layout-left-rows` | Title and subtext on the left, centered vertically, both optional. Takes 36% of the width; `data-header="wide"` gives 45% | Top to bottom on the right, wrapping into columns |

**Distribution.** In the three content layouts, every piece gets the same width and height, the cells fill the space evenly in both directions, and the last line is partial. `deck-stage.js` sets the grid from the piece count: lines = ⌈n ÷ max⌉, cells per line = ⌈n ÷ lines⌉.

| Pieces | Top header and columns (max 5 per row) | Top header and rows (max 5 per column) | Left header and rows (max 3 per column) |
|---|---|---|---|
| 1–3 | 1×1, 2×1, 3×1 | 1×1, 1×2, 1×3 | 1×1, 1×2, 1×3 |
| 4 | 4×1 | 1×4 | 2×2 |
| 5 | 5×1 | 1×5 | 3 + 2 |
| 6 | 3×2 | 2×3 | 2×3 |
| 7–8 | 4 + 3, 4×2 | 4 + 3, 2×4 | Too many: split the slide |

`data-max` on `.slide-pieces` changes the maximum, for a wrapping, left-aligned (or top-aligned) look: five pieces with `data-max="3"` give a row of 3 and a row of 2. If the pieces change after mount, call `deck.layoutPieces(container)`.

**Choosing a layout.**

- One point and one chart: top header and columns, with one piece.
- Small multiples or a comparison of 2–5 equal views: top header and columns.
- Stacked series that share an x axis, or ranked items read down: top header and rows.
- A longer argument with a few supporting views: left header and rows.
- More than six pieces on a slide usually means two slides.

The pieces are usually charts. A text piece holds a short blurb or a big figure (`.piece-value`) from the data. An image piece holds an image packaged under `content/`. The title is optional on content slides; leave it out only when the slide before has set up the point.

## Typography

The deck sets its own type scale: the `--type-*` role variables on `.deck` in [slide-layouts.css](resources/slide-layouts.css). This section is layer 2 ([design-system.md](../../../3-design/design-system.md), Style layers): it sets each role's size, and its weight, case, and tracking where the deck treats it. The family and color of each role come from the tokens through design-system.md, Type hierarchy, so a user's look reaches every slide. Sizes are canvas px on the 1920×1080 stage, read from across a room.

| Role | Variable | Size | Weight, case, tracking | Leading | Used for |
|---|---|---|---|---|---|
| Display | `--type-display` | 128 | tracking −0.015em | 1.0 | Title slide, the one big figure |
| Title | `--type-title` | 64 | tracking −0.015em | 1.1 | The slide's point, as a sentence |
| Dek | `--type-dek` | 40 | | 1.3 | One line of scope under the title |
| Heading | `--type-heading` | 36 | | 1.2 | Piece titles |
| Body | `--type-body` | 32 | | 1.5 | Text pieces and bullets |
| Label | `--type-label` | 26 | | 1.2 | Chart category and value labels, legends |
| Eyebrow | `--type-eyebrow` | 24 | uppercase, tracking +0.08em | 1.2 | Section label above the title |
| Meta | `--type-meta` | 22 | | 1.3 | Axis ticks, source line, captions |

- **Floor: 20 canvas px** (`--type-floor`). In a pane about 1100px wide that renders at about 11px. Nothing on a slide is smaller, including chart ticks.
- **Four tiers on a content slide:** title, dek or heading, label or body, meta. A slide that needs more is doing two jobs.
- **The source line sits at the meta tier**, never at the label or body size.
- **Change the scale as a whole.** If the spec asks for a denser or louder deck, change the variables together and keep the steps between them. Don't resize one element on one slide.

**Density budget.** The canvas never reflows, so text has a budget. When content goes over it, split the slide; never shrink the type below its tier.

| Element | Budget |
|---|---|
| Slide title | 2 lines, about 70 characters |
| Dek | 1 line, 2 at most |
| Text piece, half width | 3 bullets of about 15 words, or 2 short paragraphs |
| Text piece, full width | 5 bullets of about 15 words |
| Chart category label | 1 line, about 28 characters; truncate the rest with "…" and show it in full in the tooltip |
| Bar or row chart | Rows at least 2 × `--type-label` tall: about 10 rows in a full-height piece, 6 in a half-height one |

## Slide transitions

Set the deck default on the root (`data-transition`), and override it per slide on the slide that comes in. The transition plays in Presentation and Slide views; Grid view changes selection instantly. Going backward reverses the direction. Under `prefers-reduced-motion: reduce`, every transition is instant.

| Transition | Value | What it does |
|---|---|---|
| **Instant** | `none` | No animation. The default when nothing is set |
| **Slow fade-in** | `fade` | The incoming slide fades in over the outgoing one (`--deck-fade-duration`, 2 × `--da-dur-slow`) |
| **Push-in** | `push` | The incoming slide enters from the right and pushes the outgoing one off to the left (`--deck-move-duration`) |
| **Move-in** | `move` | The incoming slide moves in from the right and covers the outgoing one, which stays still |

Use one transition for the whole deck, and at most one other for a deliberate break, such as a push into each new section. Instant or slow fade suit most data decks; a moving transition draws the eye away from the chart.

## Spec sections

Add a `## Slides` section to `DESIGN.md`. For each slide it records the slide `id`, its section, layout (and alignment for title slides), its pieces and what each proves, the transition if it differs from the deck default, and its speaker notes (the user's, or the drafted talk track). It also records the deck default transition and the starting view.

**Checks** ([verify-spec.md](../../../3-design/verify-spec.md)):

- [ ] Every beat in the Story section maps to a slide, and the first slide states the headline.
- [ ] Every slide has a stable `id`, a layout from Slide layouts, and no more than six pieces.
- [ ] The last slide states the recommendation and what the data doesn't show.

## Practices for this template

- One point and one chart per slide.
- Titles are sentences. Read in sequence, they tell the argument. Test by reading only the titles (Grid view shows them all at once).
- The first slide states the answer, not the topic.
- Figures and anything that turns on a number come from the data, not typed in.
- Confirm the headline and 3–5 beats against aggregates before handing off. Drop or rewrite a claim the data does not support.
- Draft speaker notes for every slide in its `<aside class="slide-notes">`, unless the user gave their own. Keep each note under about 60 words, in two paragraphs (a blank line between them):
  - **Talk track:** one to three sentences, in the presenter's voice, that say the point and lead into the next slide. Don't read out the title.
  - **`Additional info:`** not part of the talk track: one fact the slide leaves out but the presenter may be asked about: how a measure is defined, a caveat, the scope or date range, or the figure behind the chart. It comes from the data or from the user, never a guess.
- Notes are saved text and don't refresh with the data. Use only figures you checked against the aggregates, and put any figure that has to stay current on the slide, filled from the data.
- Typical failures: slides that are data dumps; titles that name a topic so the sequence does not read as a story; text over the density budget, which clips or runs into the source line.

## Verify

App checks for [verify-app.md](../../../4-build/verify-app.md), Template:

- [ ] **The titles read as the story**, in order, with no other text (the report's `slides` list). *Read.*
- [ ] **Every slide is within the density budget** (Typography) and has a stable `id`. *Report, grep.*
- [ ] **Each slide's chart is drawn when its slide is shown**, in Presentation, Slide, and Grid views. *Report (the check renders Grid view first).*
- [ ] **Every slide has a speaker note** in its `<aside class="slide-notes">`: a talk track, then an `Additional info:` paragraph (Practices for this template). *Read.*

## Tricky builds

The deck stage holds all slides in the page and shows one at a time. Render each slide's data when it first becomes active, and the next slide just ahead of it, unless the deck is small. Native Tableau Story points can approximate the vehicle when a data app is not required.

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
| Message on each slide, order of slides, which chart proves each beat, layouts and transitions | Which slide is showing, which view, whether notes show |
| Insight and recommendation | Optional slide-level filters, if any |

## Combining

Often ends in a `general-dashboard` or `what-if` so the audience can ask their own questions or try the recommendation (`Ends in explorer: yes` or a what-if join). The last slide hands off filters, selection, or lever starting points. Say what the viewer meets where they join.
