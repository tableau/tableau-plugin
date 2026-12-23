# DESIGN.md template

The skeleton for the design spec (Phase 3, Step 6). Write it to `$WORK/design/DESIGN.md`. Phase 4 copies it to `Resources/DESIGN.md`, it is packed into the `.twbx`, and it is kept current whenever the app changes.

- Keep the header lines first and exactly in this form: they are read back when the app is changed later.
- Use the same ids everywhere: region ids, query ids, and state names in this file are the ids in `app.js`.
- Drop the sections that don't apply (Story, Model), and write "none" rather than leaving a needed section empty.
- **No secrets, credentials, or row-level values:** anyone who can download the workbook can read this file. Aggregates the app already states are fine.
- If the file has blocks between `<!-- build-record:start ... -->` and `<!-- build-record:end -->` markers, another skill owns them. Never edit inside them, and keep them when you rewrite the rest.

```markdown
Template: <name> | none
Variant: <variant>                           (only when the template has variants)
Combined with: <names> | none
Design system: <preset name> | custom | none
Tokens source: preset | described | file     (omit when Design system is none)
Theme: light | dark | both                   (omit when Design system is none)

# <App Name>: design

## Frame
- Purpose:
- Audience:
- Decision:
- Seen as: presented live | read alone | checked regularly
- Datasources: <caption> (published: <contentUrl> | embedded: <file>), ...

## Priorities
| # | Item (question, claim, or decision) | Action it enables | Comparison | Status |
|---|---|---|---|---|
| 1 | | | target / prior / baseline / none | supported / assumed / blocked |

## Regions
In reading order. Joins between combined templates are named here.
| Region id | Job (item #) | Priority | Placement | Narrow pane |
|---|---|---|---|---|
| header | Scope, as-of, how to interact | — | top | stays |

## Controls and state
| State | Type | Default | Kind | Set by | Re-runs queries |
|---|---|---|---|---|---|
| region | string or null | null (all) | semantic / UI-only | filter control | q_... |

Actions: source → trigger → type → targets → on clear.

## Data map
| Query id | Datasource | Fields (aggregation) | Filters and sort | Grain | Depends on state | Feeds regions |
|---|---|---|---|---|---|---|
| q_... | | Sales (SUM), Region | sort Sales desc | Region | region | primary-view |

## Views
| Region id | Form | Encodings | Title | Benchmark and annotations | Label plan | Interaction | Caveat |
|---|---|---|---|---|---|---|---|

## Story                                       (storytelling templates)
Headline, beats (claim | region | query | fields), what the data doesn't show,
Validated: <date, rows per query>, Confirmed by user: yes. See confirm-story.md.

## Model                                       (what-if)
Outcome (field, direction, goal); scope; questions offered; levers (meaning,
range, range basis, dependencies); cases (name, levers); baseline; goal-seek
objective and bounds; formula or method; reliability (or "unverified"); limits;
figures with source tags (observed | override | calculated) and their inputs.

## Look
- Accent used for:
- Palettes: categorical / sequential / diverging, per view
- Status cues:
- Type scale: the template's Typography section, or the default scale (design-system.md)
- Values changed from the source, and why (contrast fixes):
- Roles from the user's file / roles left at the default   (Tokens source: file)

## External origins
none | <origin>: why

## Assumptions
- ...

## Open items
- ...
```
