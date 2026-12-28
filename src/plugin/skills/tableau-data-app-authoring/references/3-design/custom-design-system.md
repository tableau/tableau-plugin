# Custom design system

How to design a look the agent generates rather than copies: `Tokens source: described`, or restyling an app with `Design system: none`. Phase 3, Step 5 reads this file before building `design-tokens.css` for those cases ([design-data-app.md](design-data-app.md)). A preset, or a user's file, doesn't need it: those values are copied or mapped as [design-system.md](design-system.md), Deriving values, says.

Everything in [design-system.md](design-system.md) still applies: the token contract, the Rules (contrast, grey plus one accent, status never color alone), the type hierarchy, and the font limits. This file decides the *character* of the values; design-system.md decides what they must satisfy. Where they conflict, design-system.md wins.

A preset was designed by someone. A look you generate (`described`, or restyling an app with `none`) was not, and left alone it drifts to the most likely answer: a white page, an indigo-to-violet accent, Inter, rounded cards with soft shadows, and a row of KPI tiles with an icon in a tinted circle. That look belongs to no one and could be any product. Generated output that looks this way is called *AI slop*. The sections below keep a custom look authored for this app.

## Start from a visual thesis

Before choosing any value, write one sentence that names the look and why it fits: *"A ledger look for the finance close: warm paper, ink-black text, one oxblood accent, tight tabular figures, hairline rules, no shadows."* Draw it from what you know: the audience and occasion (a board review, an ops wall screen, a field team on a laptop), the user's brand, and the domain of the data. Good sources include print editorial, financial ledgers, cartography, instrument panels, engineering drawings, and the user's own materials. Then derive every token from the thesis, so the values agree with each other instead of each being a separate default. Record the thesis as the first line of DESIGN.md `## Look`.

- **Vague descriptions get concrete directions.** If the user says "modern", "clean", "professional", or "make it pop", don't guess. In the same message, offer two or three named directions, each in one line (thesis, palette, type, and the one device it uses), with one restrained option among them, and let the user pick. On an unattended run, pick the one that best fits the audience and record it as an assumption.
- **Honor what the user named.** A color, font, or reference the user gave is part of the thesis, never something to replace.

## Commit to the palette

- **One dominant tone and one sharp accent** beat a timid, evenly spread palette. The surface and text set the mood (warm paper, cool slate, deep ink, true dark); the accent is the one color the eye goes to. This is the visual side of *grey plus one accent* in design-system.md, Rules.
- **Neutrals have a temperature.** Tint the surface, panel, border, grid, and `color-neutral-mark` toward the thesis (warm or cool) instead of pure `#fff` and default greys. Keep them in one family so they read as one system.
- **Choose light or dark for the occasion**, not by habit. A wall screen or a dramatic deck may want dark; a printed or read-at-a-desk report wants light.
- **`series-*` is designed, not a rainbow.** Space the hues evenly in lightness so none dominates, put the accent's hue first or leave it out, and test the order for color-vision deficiency.

## Make type carry character

Fonts are limited here: the Tableau families and Benton Sans, the fallback stack, or a font the user confirms may be redistributed (design-system.md, Fonts). A CDN font is not an option. So character comes from how the families are used, not from finding an unusual typeface:

- **Pair roles on purpose.** Contrast `font-story` with `font-text`, a light display figure with a medium label, so title, dek, and body are clearly different voices.
- **Use case, tracking, and figures.** Eyebrows in tracked uppercase, display figures tightened, `font-variant-numeric: tabular-nums` for every column of numbers.
- **A fallback stack is not a choice.** Don't present `system-ui`, Inter, Roboto, or Arial as the look; it is only what renders when a family is missing. Never name a font the package doesn't load, because it falls back silently.

## One atmospheric device, kept behind the frame

A look needs one recognizable device, not many: hairline rules between sections, a strong left rule on panels, a tinted header band, an oversized display figure, a subtle paper grain on the page surface. Pick one and use it consistently.

- **Never behind data.** The area inside a chart, and anything under text, stays a flat token color. Gradients, textures, and images go only on the outer page surface, and only if contrast still holds.
- **Flat beats lifted.** Depth comes from tone and hairlines. Don't add shadows, glows, or glass blur to make containers look designed.

## Motion is one entrance, at most

At most one orchestrated entrance on load (content fading or rising in, staggered with `animation-delay`), on `dur-*` and `ease-out`, inside `prefers-reduced-motion: no-preference`. No looping animation, no motion on every hover, and no animated number counters that delay reading the value.

## Avoid these

These are the signs of a look no one chose. Use one only when the user asks for it or the thesis needs it, and say why in DESIGN.md.

- Purple, indigo, or violet accents and blue-to-purple gradients, especially on white
- Gradient text, neon glows, glassmorphism, and blurred colored blobs in the background
- Every container a rounded card with a drop shadow; large radii on everything
- KPI tiles with an icon in a tinted circle, and emoji as icons or bullets
- Evenly spread multi-hue palettes where every mark gets its own color
- A generic "SaaS dashboard" layout imposed on a template that has its own grammar
- The same custom look reused for every app, whatever its audience
- Process labels in the app: "Custom theme", "Option B", "AI-generated", "Preview", template or preset names

**The swap test.** Cover the title. If the app could belong to any product in any industry, the thesis isn't showing. Strengthen the one device, the palette's temperature, or the type pairing until it couldn't.

