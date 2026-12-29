# Custom design system

How to invent a look for an app when no one has designed one: `Tokens source: described`, or restyling an app with `Design system: none`. Phase 3, Step 5 reads this file before building `design-tokens.css` for those cases ([design-data-app.md](design-data-app.md)). A preset, or a user's file, doesn't need it: those values are copied or mapped as [design-system.md](design-system.md), Deriving values, says.

This is a method, not a style. It doesn't tell you what the app should look like. It shows how to get from a brief to a look made for this app, and from that look to a full token library. [design-system.md](design-system.md) holds the frame: the core tokens the shared code reads, and the must-do and must-not-do rules that protect reading the data. Inside those limits, everything is open.

**Why a method.** Left alone, generated design drifts to the most likely answer: a white page, an indigo accent, Inter, rounded cards with soft shadows, a row of KPI tiles. Users call it *AI slop*. The usual escape becomes its own default too (cream paper, a serif, thin rules). Rules against particular looks only move the default somewhere else. What works is a process that starts from this app's brief and pushes past the first idea.

## 1. Read the brief

Before thinking about any look, answer these from the Frame, the user's words, and the data. Write the answers down; every later choice traces back to them.

- **Occasion.** Where and how is it seen? A board meeting on a projector, a wall screen across a room, a laptop at a desk, a phone in the field, a deck sent ahead and read alone.
- **Audience.** Who reads it, how often, and with how much time? An executive glancing for a minute, an analyst living in it daily, a customer seeing it once.
- **Mood.** What should it feel like? Use the user's words if they gave any. If they didn't, infer from occasion and audience: urgent, calm, celebratory, rigorous, warm, technical.
- **Density.** How much is on screen at once? A dense operational view and a sparse story need different rhythm, type size, and amounts of decoration.
- **Givens.** The user's brand colors, fonts, logo, references, or a look they pointed at. These are fixed inputs, never something to replace.
- **The data's own character.** What is the subject? Energy, money, patients, freight, weather, players. What does the app need to make obvious? The subject is often the richest source of ideas.

## 2. Gather references outside dashboards

Dashboards look alike because they borrow from each other. Look elsewhere for a world the look could come from, and let the subject and audience point the way. Places to start, not a list to choose from: IDE and terminal themes, transit maps and wayfinding, film titles and posters, sports broadcast graphics, scientific journals, field notebooks, instrument panels, packaging, architecture, a regional craft or print tradition, the user's own materials.

From each reference, take *qualities*, not surfaces. What makes it feel the way it does? The temperature of its color, the voice of its type, how tight or open it is, how it creates depth, the one thing you'd remember it by. Copying a reference's look produces a pastiche. Borrowing its reasoning produces something new.

## 3. Diverge: sketch several directions

Write three or more directions before choosing one. Make them far apart. The first idea to arrive is usually the most likely one, which is the generic one. Treat it as the baseline to move away from.

Vary the directions on several axes at once:

- light or dark ground
- the voice of the type (precise, loud, literary, mechanical, friendly)
- the palette's temperature and how saturated the accent is
- tight or open rhythm
- how depth works (flat tone, lifted shadows, glow, translucency, texture)
- the memorable device

Each direction is one sentence that makes four choices: **typography**, **palette**, **layout system** (spacing rhythm, alignment, panel treatment inside the template's structure, which the template owns per design-system.md, Style layers), and **one atmospheric or graphic device**.

**Illustrations only. Don't copy these.** The lines below show how far apart directions can be and how specific one sentence should get. They aren't a menu. Don't reuse one, adapt one, or borrow its devices because they appear here. A direction that resembles an example more than it fits its own brief has failed.

- *Example only, energy-grid ops wall:* near-black with a faint green cast, phosphor-green accent for live alerts, a monospace for figures, a tight grid of borderless panels, a subtle scan-line texture on the page.
- *Example only, quarterly story for a consumer brand:* the brand's coral as a full-bleed header field, a characterful grotesk at display size, generous whitespace, soft layered shadows that lift each chapter.
- *Example only, field-sales leaderboard on a tablet:* sports-broadcast energy, condensed uppercase type, a strong team color against charcoal, a diagonal band behind the title.

## 4. Critique and converge

Test each direction against the brief, then pick one or combine the strongest parts.

- **Does it answer the brief?** Name what in the occasion, audience, mood, density, or subject each choice comes from. A choice you can't trace is a default in disguise. A look that is stylish but could suit any brief hasn't been designed for this app.
- **The swap test.** Imagine it with the title covered. Could it belong to any product in any industry? Then push the type, the palette, or the device further.
- **Is it a probable answer?** These turn up when no one made a choice. Any of them can be right when the brief asks for it, but notice when a direction lands on one by drift:
  - purple or indigo accents, blue-to-purple gradients on white
  - Inter, Roboto, Arial, or system fonts presented as the look
  - every container the same rounded card with the same soft shadow
  - KPI tiles with an icon in a tinted circle; emoji as icons
  - evenly spread multi-hue palettes
  - cream paper, a serif, and thin rules chosen because they look "editorial"
  - a generic SaaS dashboard layout laid over a template with its own grammar
  - the same look as the last app you made
- **Does it leave room for the data?** The device and the depth treatment should frame the charts, not compete with them (see step 6).

**Involve the user when the brief is vague.** If they said "modern", "clean", "professional", or "make it pop", show two or three of your directions in one line each, including one restrained option, and let them pick. On an unattended run, pick the one that fits the audience best and record it as an assumption.

Write the chosen direction as the visual thesis, the first line of DESIGN.md `## Look`, followed by a line or two on what in the brief it answers.

## 5. Derive the token library from the thesis

Now turn the thesis into every token in the contract ([design-system.md](design-system.md), Tokens: the core, plus any optional tokens the look uses). Work group by group, and ask what the thesis implies rather than reaching for a familiar value. The values should agree with each other because they come from one idea. Start from a copy of the default preset so every name exists, then change the values.

| Group | Questions to ask the thesis |
|---|---|
| Surfaces and neutrals (`color-surface`, `color-panel`, `color-text`, `color-text-muted`, `color-border`, `color-grid`, `color-neutral-mark`) | What material or light is this world made of? Warm or cool? How do panels separate from the page: tone, line, lift, or nothing? Tint every neutral toward that temperature so they read as one family. |
| Accent (`color-accent`) | What deserves the eye in this world? The accent is the one color for the insight (grey plus one accent), so choose a color that feels like the subject's signal. |
| Status (`color-good`, `color-warn`, `color-bad`) | How does this world say "fine", "watch", and "trouble" in its own palette, while staying distinct from the accent? |
| Series and ramps (`series-*`, `seq-*`, `div-*`) | Which hues belong in this palette? Space them evenly in lightness, put the accent's hue first or leave it out, and test the order for color-vision deficiency. Ramps run from the surface toward the thesis's strongest tone. |
| Type (`font-*`, weights, leading) | What voice does each role speak in? Pick a display family with character and a readable family for text and figures, two usually, three at most. Besides the Tableau families and Benton Sans, you can bundle an openly licensed font (design-system.md, Fonts). Never name a font the package doesn't load. |
| Space and shape (`space-*`, `radius-*`) | What rhythm fits the density? Tight and gridded, or open and airy? Are corners sharp, soft, or mixed by role? |
| Depth (optional `shadow-raised`, `shadow-floating`) | How does depth work here: none, a soft lift, a hard offset, a glow? If floating things (tooltips, menus) lift, they sit visibly above resting ones. A flat world leaves these tokens out. |
| The look's own tokens | What does the thesis need that the core doesn't name: gradient stops, a texture, a rule weight, a third radius? Add them with the `--da-` prefix and list them in DESIGN.md. |
| Motion (`dur-*`, `ease-out`) | How do things move in this world: quick and mechanical, slow and smooth? Where is the one moment worth animating (often a staggered page load)? |
| The device | Which tokens carry it? A background gradient made of palette colors, a texture on the page surface, a color field, an oversized display figure. Use it consistently so it reads as one idea. |

Record in DESIGN.md why the key values are what they are, in a phrase each. That keeps the library coherent when someone changes one value later.

## 6. Check it against the data, then iterate

Render the app ([verify-app.md](../4-build/verify-app.md)) and look at it in each theme it ships.

- **The data reads first.** Charts sit on a calm plot area. Text and marks meet the contrast targets against the busiest point behind them. Motion never delays reading a value and respects reduced motion. These come from design-system.md, Must do and Must not do, and hold for every look.
- **The thesis shows.** Run the swap test again on the real render. If it reads as generic, push the weakest of the four choices further. If decoration fights the data, pull the device back rather than removing its character.
- **Nothing about the process shows.** The app never names its own design ("Custom theme", "Option B", "AI-generated", preset or template names).
