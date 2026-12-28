# Phase 2c: Choose the design tokens

Asked in the same message as the template question ([templates/routing.md](../templates/routing.md), section 5). This phase only *records* the choice. Phase 3 builds `design-tokens.css` from it ([design-system.md](../../3-design/design-system.md)).

**Output (held in the conversation):** the `Design system:`, `Tokens source:`, `Theme:`, and `Preset:` values.

## Token sets

Every source ends as one CSS file with the names in the token contract. Presets are complete files in this folder:

| Preset | File | Themes | Notes |
|---|---|---|---|
| `tableau` | [tableau.css](tableau.css) | light, dark, both | Tableau's Smooth theme, with a dark variant. Surfaces, text, accent, and chart furniture are Tableau's. Status, space, ramps, and motion are provisional extension tokens (`[EXT]`) |

To add a preset, add a `.css` file here that defines every contract name in both theme blocks, tag where its values come from, and add a row above. Presets are offered in table order. The first is the default.

## The question

Ask which design tokens the app should use:

1. **A preset**, in **light**, **dark**, or **both**. Both follows each viewer's light or dark setting. Suggest the default preset in both. With more than one preset, list each by name with a one-line description of its look.
2. **Their own tokens:** they attach a file or give its path (CSS variables, a design-token JSON or YAML, or a brand guide).
3. **Describe it:** they say what they want in words ("deep green and cream, soft corners"), and you generate the tokens.

> **2. What look should it have?**
> 1. **Tableau tokens**: light, dark, or both (follows each viewer's setting). *(Recommended: both)*
> 2. **Your own**: attach a file (CSS variables, token JSON, or brand guide) or give me its path.
> 3. **Describe it**: tell me in words, for example "deep green and cream, soft corners", and I'll generate the tokens.

- When the choice is the `tableau` preset, say once that its extension tokens (status, space, ramps, motion) are provisional.
- If the user gives a file in one theme and wants both, note that the other theme will be derived in Phase 3.
- If the host can't read the file the user gives, say so and ask for the values as text.
- If the user describes the look only vaguely ("modern", "clean", "make it pop"), offer two or three concrete directions instead of guessing ([custom-design-system.md](../../3-design/custom-design-system.md)).

### When to skip

- **The user already gave the look** (brand colors or fonts, a token file, or "use the Tableau look, dark"). Skip the question and say so in one line.
- **"You pick" or an unattended run:** the default preset in `both`.
- **An existing app:** keep the values in its `DESIGN.md`. A missing `Design system:` line means `none`: don't add tokens unless asked. Changing only the look is a change to `content/src/design-tokens.css` and these lines, with no new template pass.

## Record

```
Design system: <preset name> | custom | none
Tokens source: preset | described | file     (omit when Design system is none)
Theme: light | dark | both                   (omit when Design system is none)
```

| Choice | `Design system:` | `Tokens source:` | What Phase 3 builds |
|---|---|---|---|
| A preset | the preset name, e.g. `tableau` | `preset` | The preset file, copied verbatim |
| Described in words | `custom` | `described` | The default preset with generated values, same names |
| The user's file | `custom` | `file` | The default preset with values mapped from their file, same names |
| An app made before tokens existed | `none` | | No token file. Styled from the user's description |

An older `DESIGN.md` may say `Design system: tableau-default` with `Tokens source: tableau`. Read those as `tableau` and `preset`.
