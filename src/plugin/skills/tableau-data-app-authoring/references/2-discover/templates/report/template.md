---
name: report
label: Report
description: >-
  A page read top to bottom: the answer first, then one section per finding
  with prose beside the chart that supports it, and a method section with the
  caveats. Made for readers on their own who need the reasoning and limits, not
  only the answer. The author drives.
category: storytelling
drives: author
seen_as: [read-alone]
signals:
  strong: [document-evidence, explain, headline-and-beats]
  partial: [decide-in-a-meeting]
  against: [react-now, look-up-items, try-a-change, reach-a-target, many-fields-no-headline]
variants: {}
aliases: [report, write-up, long-form, memo, "document the analysis", evidence, "with methodology", "findings and caveats"]
data_gate: At least two dimensions or two measures, enough for several analyses.
fallback: Suggest briefing-deck if a live walk-through fits.
inputs: [headline, beats, limits]
combines_with: [general-dashboard, what-if, scrollytelling]
build_cost: 4
---

# Report

A document read alone, top to bottom, like a Google Doc, a Slack canvas, or a Notion page. It has a title, an executive summary, sections (numbered or not) with charts set in the prose, and an optional appendix and references. The insight, the narrative, and the evidence work as in the other storytelling templates. This file sets the vehicle: the document's structure, its components, how figures sit in the text, and its type.

The report has no shell. Everything it draws is content, so the build writes the CSS from this file and the tokens (layer 2; [design-system.md](../../../3-design/design-system.md), Style layers).

## Inputs to confirm

Run [confirm-story.md](../confirm-story.md) in Phase 2b: the headline (the executive summary), 3–5 beats (each beat becomes a section), and what the data doesn't show (the method, in References or the appendix).

## Purpose

- **Goal.** Explain findings so a reader on their own can follow the reasoning and the limits.
- **Task.** Document what was analyzed, what was found, and what the data can't say.
- **Audience.** Readers who need evidence and caveats, not only the answer. They read at their own pace, so the report can carry more detail than a deck, but not more words than the claims need.

## Layout or structure

The document runs in this order. Each part has one job.

| Part | Required | Job |
|---|---|---|
| Header | yes | Optional kicker, the title (the answer or the question), a dek (one line of scope), and a byline (date, datasource, as-of) |
| Executive summary | yes, unnumbered | The answer, the 2–4 findings behind it, and the recommendation, in 150 words at most |
| Evidence summary | no | One table or figure right after the summary that gives the whole answer at a glance |
| Contents | no | Links to the sections; include it when there are more than three |
| Sections | yes | One per beat, with subsections when a finding has parts; numbered `1`, `1.1`, `1.1.1` unless numbering is off (Numbering) |
| Appendix | no, lettered when numbered | Detail that supports a section but would slow it: breakdowns, full tables, extra method (`A`, `A.1`) |
| References | no, unnumbered | Footnotes, sources, and an optional About the data subsection: definitions, method, notes, corrections |
| Provenance | yes | Datasource name and as-of time, at Meta size, at the foot |

- **The page is a centered column** with a text measure of about 68ch, on `--da-color-surface`. Figures and column rows can break out of it (Figure width, below).
- **One left edge.** The header (kicker, title, dek, byline, and any rule under it), the summary, Contents, and every heading and paragraph start at the same x as the body text. Never put the header in a full-width band while the body sits in the centered column. A long title wraps inside the column rather than widening it; the title budget (Typography) keeps it to 2 lines. A rule spans the text column, not the pane.
- **Sections are separated by space**, not rules. Each section and subsection has a stable `id`, so Contents and footnotes can link to it.
- **Headings form a real outline**: one `h1` (the title), then `h2` for sections, `h3` for subsections, and `h4` for a third level. Never skip a level, and never leave a lone subsection (a `1.1` needs a `1.2`).

### Numbering

Section numbering is optional, set once for the whole document with `data-numbering` on the report root:

| Setting | Headings | Use when |
|---|---|---|
| `on` (default) | `1  Where the growth came from`, `1.1  New customers`; appendix `A`, `A.1` | More than three sections, subsections, or a reader who will cite sections ("see 2.1") |
| `off` | The heading text alone | A short report, three sections or fewer and no subsections, or a canvas-style page meant to feel informal |

It's all or nothing: never number some sections and not others. The outline rules (no skipped levels, no lone subsection) apply either way. Figure numbers ("Figure 1.") stay on in both settings, because the prose cites figures.

When on, numbers sit on the heading line, before the text, in `--da-color-text-muted` with tabular figures. They replace an eyebrow; the report has none in either setting. Generate them with CSS counters from the heading order and never type them into the heading text, so adding or moving a section renumbers everything.

- The executive summary, the evidence summary, Contents, and References are unnumbered (`.unnumbered`, skipped by the counters).
- The appendix resets the counters and uses capital letters: `A`, `A.1`. With numbering off, the appendix is headed "Appendix" and its sections carry text only.
- Figures have their own counter, independent of sections: "Figure 1.", "Figure 2.". The appendix continues it.
- Cross-references follow the setting: "see 2.1" when on, "see New customers" (a link to the heading) when off.

```css
.report { counter-reset: h2 fig; }
.report h2:not(.unnumbered) { counter-increment: h2; counter-reset: h3; }
.report h3:not(.unnumbered) { counter-increment: h3; counter-reset: h4; }
.report h4:not(.unnumbered) { counter-increment: h4; }
.report:not([data-numbering="off"]) h2:not(.unnumbered)::before { content: counter(h2) "\2002"; }
.report:not([data-numbering="off"]) h3:not(.unnumbered)::before { content: counter(h2) "." counter(h3) "\2002"; }
.report:not([data-numbering="off"]) h4:not(.unnumbered)::before { content: counter(h2) "." counter(h3) "." counter(h4) "\2002"; }
.report :is(h2, h3, h4)::before { color: var(--da-color-text-muted); font-variant-numeric: tabular-nums; }
.report .appendix { counter-reset: h2; }
.report:not([data-numbering="off"]) .appendix h2::before { content: counter(h2, upper-alpha) "\2002"; }
.report:not([data-numbering="off"]) .appendix h3::before { content: counter(h2, upper-alpha) "." counter(h3) "\2002"; }
.report figure { counter-increment: fig; }
.report figcaption .fig-title::before { content: "Figure " counter(fig) ". "; }
```

### Contents

A nested `<ol>` inside `<nav aria-label="Contents">`, linking to the `h2` and `h3` headings by `id`, two levels deep at most. With numbering on, number its entries with the same scheme (CSS counters on the list, or the numbers computed from the same data); with it off, the entries are the heading text alone, with the nesting shown by indent. Generate it from the same section list that renders the sections (Tricky builds), so it can't drift from the headings.

```css
.report nav ol { list-style: none; counter-reset: toc; padding-left: 0; }
.report nav ol ol { padding-left: 2.2em; }
.report nav li { counter-increment: toc; }
.report:not([data-numbering="off"]) nav li::before { content: counters(toc, ".") "\2002"; color: var(--da-color-text-muted); font-variant-numeric: tabular-nums; }
```

### Components

Every component is optional. Use one only when it does a job the plain text can't.

| Component | Markup | Use it for | Don't |
|---|---|---|---|
| Divider | `<hr>` | A deliberate break inside a long section, such as before a change of subject | Separate sections; space does that |
| Callout | `<aside class="callout" data-tone="info\|good\|warn\|bad">` with a bold lead word | The one thing a skimmer must not miss: a recommendation, a caveat that changes the conclusion, a definition | Use more than about one per section, or put a figure's Note in one |
| Footnote | `<sup><a href="#fn-n" id="fnref-n">n</a></sup>`, and an `<ol>` in References whose items link back (`↩`) | A source, a definition, or an aside that would break the sentence | Carry a caveat the reader needs to reach the right conclusion; that goes in the prose |
| Quote | `<blockquote>` with an optional `<cite>` | A stakeholder's words, a policy, or a survey response that is itself evidence | Restate the report's own claim as a pull quote |
| Columns | `<div class="cols" data-cols="2">` | Content that is read side by side (below) | Split prose that is read in sequence |
| Figure | `<figure>` with `<figcaption>`, a view, a Note, and a Source | Any chart or table that supports a claim (Figures in the text) | Show a view the prose never uses |
| Scrolly passage | `<section class="scrolly">` (below) | One sequence that builds, such as a map, a timeline, or a change of scale | Use more than one or two per report |

- **Callout tone** draws a left rule and a light panel tint in `--da-color-accent` (info), `--da-color-good`, `--da-color-warn`, or `--da-color-bad`. The tone is always paired with a word ("**Recommendation.**", "**Caveat.**"), never color alone. Body size, `--da-radius-sm`.
- **Columns** are 1 by default. `data-cols="n"` sets `grid-template-columns: repeat(n, minmax(0, 1fr))`, so the columns are even, with a gap of `--da-space-lg`. They step down as the pane narrows, by a container query on the column row (for example 4 → 2 → 1, or 3 → 1), and never squeeze text below about 30ch per column.
  - Prose: 3 columns at most, for parallel short items (three options, three regions), each led by a bold phrase or an `h4`.
  - A row of figures: up to 6 columns, following chart-design.md, Grouped charts.
  - A stat row: 2–4 key figures from the data, each a value at Title size in `font-display` with a Meta-size label under it. It states the numbers the section is about; it doesn't replace the sentence that interprets them.
- **Figure width** (`data-width` on the `<figure>` or the column row) sets how far it breaks out of the text column:

  | Width | Size | Use |
  |---|---|---|
  | `inset` | About half the measure, floated beside the text or set between paragraphs | A small supporting chart, a sparkline, a key number |
  | `body` | The text measure (default) | Most figures |
  | `wide` | About 1.5× the measure, centered | Small multiples, long time series |
  | `full` | The pane edge, with the caption still on the text measure | A map or one dominant chart |

  An `inset` figure drops to `body` in a narrow pane.
- **Scrolly passage:** a sticky figure that steps through states as short text steps scroll past it, then returns to normal flow. It sits inside one section, and its figure carries a figure number, a Note, and a Source like any other. Each step is one or two sentences. The mechanics (sticky stage, step observer, reduced motion) follow [scrollytelling/template.md](../scrollytelling/template.md); don't repeat them here. Keep it to one or two per report, so the report stays a document.

### Inline formatting

- **Lists:** bullet lists for parallel items, numbered lists for steps or a ranking. Two levels of nesting at most. A list item is one line or one sentence; longer belongs in a paragraph.
- **Bold** for the lead phrase of a list item or the one term a skimmer should catch. Not for whole sentences.
- **Italic** for a term being defined, or a title.
- **Code badges** (`<code>`, a `--da-color-panel` background with `--da-radius-sm`) for field names, filter values, and calculations, as the reader would see them in Tableau: `Order Date`, `Region = West`.
- **Legend words:** a series or category name in the prose or a figure title, colored to match its marks and paired with a small swatch or an underline in the same color, so it isn't color alone. They let the text act as the chart's legend ([chart-design.md](../../../3-design/chart-design.md), Labels and legend).
- **Links** to other sections by id ("see 2.1"), and to figures ("Figure 3").

## Primary interaction

Scroll and in-page links (Contents, section cross-references, figure citations, footnotes and back links). A scrolly passage steps its figure as the reader scrolls. Filters, if any, are fixed to the values the method states. The reader doesn't reshape the analysis.

## Writing: the inverted pyramid

Lead with what matters most, at every level, so a reader who stops early still has the point.

- **Document.** The executive summary gives the answer, the 2–4 findings behind it, and the recommendation. Sections are ordered by importance, not by the order the analysis ran. Method and caveats come late, and detail goes to the appendix.
- **Section.** The first paragraph gives the finding and its number from the data. Then the evidence (the figures and what they show), then the nuance and the exceptions. The section heading and the chart titles share the claims between them (Heading vs. chart title, below).
- **Paragraph.** Lead with the topic sentence. Most paragraphs run 25–60 words, about 90 at most. A section is usually 2–5 paragraphs around its figures.
- **More detail than a deck, not more words.** The reader has time for reasoning and limits; spend it on those. Cut any sentence that doesn't support a claim, and any figure the prose doesn't use.

## Figures in the text

A figure is a view chosen by [chart-selection.md](../../../3-design/chart-selection.md) and drawn by [chart-design.md](../../../3-design/chart-design.md), or a group of panels. Its title, subtitle, labels, annotations, note, and source follow chart-design.md, Text on the chart; a group of panels follows chart-design.md, Grouped charts. This section adds what a report does on top.

### Report figures

- **Numbered.** The figure counter prefixes each title: "Figure 1." A group of panels is one figure: one `<figure>`, with panels as `<div class="panel">` inside it, so the counter counts the group once. Panel titles take the H3 role.
- **Markup.** The title and subtitle go in `<figcaption>` above the view. The note and source come after the view, in that order.
- **Every figure has a title and a source.** A report is read without its author and gets shared on, so a figure's source is never left to a shared provenance line alone. A note appears only when the reader needs it.
- **In a row of figures** (Columns), the panels step down with the Columns rule in a narrow pane and keep their shared scales.

### Explaining the chart in the body

The prose and the figure split the work:

- **Before the figure:** one sentence that states the takeaway and its key number, so the reader knows what to look for. "Most of July's growth came from first-time customers, who made up 61% of orders."
- **After the figure:** what the chart can't say on its own: how big the change is against a benchmark, the exception, the cause or context, and what it means for the decision. Quote the one or two numbers that matter, not every label.
- **Don't narrate the chart.** Avoid "The chart above shows…". State the finding and let the figure prove it. When the figure isn't next to the text, cite it: "(Figure 3)".
- **Every figure is set up by the prose, and every claim that rests on a chart has one.**
- **Caveats:** one that changes how to read the chart goes in its Note; one that changes the conclusion goes in the prose, or a Caveat callout.
- **Numbers in the prose come from the data**, bound to the same queries as the figures, never typed in.

### Heading vs. chart title

The section heading and the chart titles share the claims (chart-design.md, Title and subtitle). In a section with one figure, the heading states the claim, and the chart title names the measure or adds a second point. In a section with several figures, the heading can be a short theme ("Where the growth came from"), and each chart title carries its own claim.

## Typography

The report sets its own scale as rules, not fixed sizes. The build picks two numbers, a base and a ratio, and derives every role from them. This is layer 2 ([design-system.md](../../../3-design/design-system.md), Style layers and Type hierarchy): families and colors come from the tokens, so a user's look reaches the whole document.

- **Base** (Body size): 15–18px; start from 16. Never below `--da-text-body`. Pick it so a line holds about 60–75 characters at the text measure.
- **Ratio r:** one ratio for the whole document, from 1.2 (dense) to 1.333 (airy); 1.25 by default.
- **Every role is base × r^n**, written with `calc()` on the report root, so changing the base or the ratio moves the whole scale together. Set the standard role variables too (`--type-title`, `--type-heading` = H3, `--type-dek`, `--type-body`, `--type-label`, `--type-meta`, `--type-floor`), so charts land on the same ladder.

| Role | Element | Step n | Family | Color | Leading |
|---|---|---|---|---|---|
| Title | `h1` | +4 | `font-story`, tracking about −0.015em | text | 1.1 |
| H1 | `h2` (section) | +3 | `font-title` | text | 1.2 |
| H2 | `h3` (subsection) | +2 | `font-title` | text | 1.25 |
| H3 | `h4`, figure and panel titles | +1 (0 when r ≥ 1.3) | `font-label` | text | 1.3 |
| Dek | Header subtitle, figure subtitle | +1 in the header; 0 in a figure | `font-text` | muted | 1.3 |
| Body | `p`, lists, callouts | 0 | `font-text` | text | 1.5–1.6 |
| Label | Chart labels | −1 | `font-text`; the focal label `font-label` | text | 1.2 |
| Meta | Notes, sources, footnotes, byline, ticks | −1 to −2 | `font-text` | muted | 1.3 |

```css
.report {
  --r: 1.25;
  --type-body: 16px;
  --type-h3: calc(var(--type-body) * var(--r));
  --type-h2: calc(var(--type-h3) * var(--r));
  --type-h1: calc(var(--type-h2) * var(--r));
  --type-title: calc(var(--type-h1) * var(--r));
  --type-label: calc(var(--type-body) / var(--r));
  --type-meta: max(var(--type-floor), var(--type-label));
  --type-floor: 11px;
}
```

**Contrast rules:**

- **Adjacent tiers differ in at least two of size, family (weight), and color.** When two tiers share a size (H3 and Body at a high ratio), H3 must be the heavier family and the spacing must set it apart.
- **Heading weight never drops as size goes up.** Every heading is at least as heavy as the one below it.
- **Space binds a heading to its own text.** The space above a heading is about twice the space below it.
- **Title to Body is at least 2×.** Below that, the hierarchy reads flat. In a narrow pane, lower the ratio, not the base.
- **The floor is 11 rendered px.** At a small base, Meta stops at the floor and differs by color instead.
- **Responsive:** the base and ratio may step down in a narrow pane (for example r 1.25 → 1.2 under about 600px); the steps stay the same.
- **Five reading tiers at most:** Title, H1, H2, H3, and Body. The Dek appears only in the header and figure captions, and Label and Meta only in figures and the foot. No eyebrow role: the section number, or the heading alone when numbering is off, does its job.

**Budgets.** The title is 2 lines at most; a heading is 1 line (about 60 characters); the executive summary is 150 words at most; a paragraph is about 90 words at most.

Record the base and the ratio in `DESIGN.md`.

## Spec sections

Add an `## Outline` section to `DESIGN.md`. It records the base and ratio and the numbering setting (`on` or `off`); then, for each section in order, its `id`, level, heading, the beat it carries, and its components; for each figure, its title, panels (if any), width, Note, Source, the lead-in sentence that sets it up, and its query ids; and the footnotes and references.

**Checks** ([verify-spec.md](../../../3-design/verify-spec.md)):

- [ ] Every beat in the Story section maps to a section, in order of importance, and the executive summary states the headline.
- [ ] Levels don't skip, and no section has a lone subsection.
- [ ] Every figure has a title, a Source, and a lead-in sentence; multi-panel figures share scales or say why not.
- [ ] Typography records a base of 15–18px and a ratio of 1.2–1.333.

## Practices for this template

- The executive summary gives the answer first. A reader who stops there has the point.
- Each section opens with its finding and its number, then the evidence, then the nuance.
- Every figure is set up by the prose, and every claim that rests on a chart has one. Don't narrate the chart.
- Section numbering is on or off for the whole document. When on, numbers come from counters, on the heading line; never typed.
- Components are optional. A section that reads well as paragraphs and one figure needs nothing more.
- Caveats are stated plainly: in the figure's Note when they change how to read it, in the prose when they change the conclusion, and in About the data or the appendix for the full method.
- Numbers in the prose and in stat rows come from the data, not typed in.
- Confirm the headline and 3–5 beats against aggregates before handing off.
- Typical failures: figures never mentioned in the text; prose that recites a chart's labels; a figure with no Source; a wall of text with no view; small multiples on different scales with no note.

## Verify

App checks for [verify-app.md](../../../4-build/verify-app.md), Template:

- [ ] **One `h1`, and the heading outline doesn't skip levels.** *Grep, or read the accessibility tree.*
- [ ] **Numbering matches the setting:** with `on`, every section and subsection is numbered by the counters (no digits typed at the start of a heading) and the appendix is lettered; with `off`, no heading or Contents entry shows a number. *Grep, screenshot.*
- [ ] **One left edge:** the title, dek, byline, headings, and body paragraphs share the same left x, and the header's rule is no wider than the text column. *Screenshot at two widths, or compare `getBoundingClientRect().left`.*
- [ ] **Contents matches the headings**: the same entries, order, and numbers (when on), and each link resolves to an `id`. *Read.*
- [ ] **Footnote references match the notes**, in order, with working back links. *Read.*
- [ ] **Every figure has a title, a Source, and a sentence before it that states its takeaway.** No "the chart above shows". *Read.*
- [ ] **Grouped figures share scales**, or their Note says why not, and have one Note and Source for the group. *Read, screenshot.*
- [ ] **Columns and wide figures step down** in a narrow pane with no horizontal scroll and no column under about 30ch. *Report at two widths, for example 1400×900 and 700×900.*
- [ ] **The executive summary alone gives the answer**, and the numbers in the prose match the data. *Read.*

## Tricky builds

- **Sections as data.** Keep the document as an array of section definitions (id, level, heading, blocks, figures with their query ids), and render the headings, the Contents, and the figure numbers from it, so they can't drift apart.
- **Numbers in prose.** Bind each number in the text to the query that the figure uses, and format it with the same number format.
- **Breakout widths.** A `wide` or `full` figure can't measure against the text column it sits in. Make the report a full-width grid with named tracks, for example `grid-template-columns: [full-start] minmax(var(--da-space-lg), 1fr) [wide-start] minmax(0, 17ch) [body-start] min(68ch, 100%) [body-end] minmax(0, 17ch) [wide-end] minmax(var(--da-space-lg), 1fr) [full-end]`. Put every child in `body`, and set `grid-column: wide` or `full` on the figure. Container queries for columns go on the figure or column row, not on the text column. Grid items don't collapse margins, so set spacing with `margin-top` only (headings about 2× their bottom margin) or the gaps double.
- **Charts in columns** read their size from the cell, not the window: observe each cell and redraw on resize, keeping the shared domains computed once for the group.
- **Native workbook.** A scrolling dashboard with text objects approximates a report; say so when that's enough. Counters, footnotes, and columns won't carry over.

## When to choose it

| Choose | When |
|---|---|
| This template | People need the reasoning and caveats, not just the answer, and read on their own |
| `briefing-deck` instead | The same argument will be presented live |
| `scrollytelling` instead | The whole argument should step a sticky chart as the reader scrolls; a report can hold one or two scrolly passages |
| An exploratory template instead | The reader needs to filter or try a change |

## What stays and what responds

| Stays (author) | Responds (viewer) |
|---|---|
| Claims, section order, which figure supports each claim, figure Notes and Sources | Scroll position, which link was followed, the step of a scrolly passage |
| Method, caveats, fixed filters | Nothing that changes the analysis |

## Combining

- Often ends in a `general-dashboard` so a reader can check a finding against the data. Carry the filters the method stated.
- Can precede a `what-if` when the recommendation is something to try.
- Can hold one or two `scrollytelling` passages inside a section; the passage follows that template's mechanics and this template's figure rules.
- Name the join in the spec.
