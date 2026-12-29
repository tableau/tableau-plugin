# Phase 2c: Choose the design tokens

Asked in the same message as the template question ([templates/routing.md](../templates/routing.md), section 5). This phase only *records* the choice. Phase 3 builds `design-tokens.css` from it ([design-system.md](../../3-design/design-system.md)).

**Output (held in the conversation):** the `Design system:`, `Tokens source:`, `Theme:`, and `Preset:` values.

## The token libraries

Every source ends as one CSS file that defines the core tokens (design-system.md, Tokens). A preset is a ready-made **token library**: **every folder in this directory that holds a `library.md` is one**, and the folder name is its key. Nothing else lists them: find them by listing this directory. Read the frontmatter of every library to offer them. Read a library's body once it is picked.

Each folder holds:

- `tokens.css`: the token file Phase 3 copies verbatim. It defines every core token in `:root` and, for each theme it offers, the dark blocks.
- `library.md`: what the library is, for the agent and for the user.

### Frontmatter

| Field | Meaning |
|---|---|
| `name` | The canonical key, the same as the folder name. It is the value recorded as `Design system:` |
| `label` | The name to show the user |
| `description` | What the look is, for you to turn into a one-line description for the user |
| `themes` | Which of `light`, `dark`, and `both` it supports |
| `order` | The order libraries are offered in. `1` is the default, used for "you pick" and unattended runs |
| `aliases` | Words a user may type to mean this library |

### Body sections

| Section | Required | Holds |
|---|---|---|
| `# <label>` and an intro | yes | The look in a few lines, and when to choose it |
| `## Where the values come from` | yes | The source of each value, matching the tags in `tokens.css` |
| `## Provisional values` | no | Values that are interim, to mention once when the library is chosen |
| `## Known weak spots` | no | Values that miss a target in design-system.md (contrast, say), kept on purpose, and how the views work around them. Phase 3 applies these to the views |
| `## Fonts` | no | Which families it names or bundles, and how they load |

### Add a library

Add a folder `<name>/` with a `tokens.css` that defines every core token (and the dark blocks for each theme it offers), tagged with where its values come from, and a `library.md` with every frontmatter field and the required sections. No other file changes.

## The question

Ask which design tokens the app should use:

1. **A preset** (a token library), in **light**, **dark**, or **both**, as its `themes` allow. Both follows each viewer's light or dark setting. Suggest the default library in both. With more than one library, list each by its `label` with a one-line description drawn from its `description`.
2. **Their own tokens:** they attach a file or give its path (CSS variables, a design-token JSON or YAML, or a brand guide).
3. **Describe it:** they say what they want in words ("deep green and cream, soft corners"), and you generate the tokens.

> **2. What look should it have?**
> 1. **Tableau tokens**: light, dark, or both (follows each viewer's setting). *(Recommended: both)*
> 2. **Your own**: attach a file (CSS variables, token JSON, or brand guide) or give me its path.
> 3. **Describe it**: tell me in words, for example "deep green and cream, soft corners", and I'll generate the tokens.

- When the chosen library has a `## Provisional values` section, say once what is provisional.
- If the user gives a file in one theme and wants both, note that the other theme will be derived in Phase 3.
- If the host can't read the file the user gives, say so and ask for the values as text.
- If the user describes the look only vaguely ("modern", "clean", "make it pop"), offer two or three concrete directions instead of guessing ([custom-design-system.md](../../3-design/custom-design-system.md)).

### When to skip

- **The user already gave the look** (brand colors or fonts, a token file, or "use the Tableau look, dark"). Skip the question and say so in one line.
- **"You pick" or an unattended run:** the default library (`order: 1`) in `both`.
- **An existing app:** keep the values in its `DESIGN.md`. A missing `Design system:` line means `none`: don't add tokens unless asked. Changing only the look is a change to `content/src/design-tokens.css` and these lines, with no new template pass.

## Record

```
Design system: <preset name> | custom | none
Tokens source: preset | described | file     (omit when Design system is none)
Theme: light | dark | both                   (omit when Design system is none)
```

| Choice | `Design system:` | `Tokens source:` | What Phase 3 builds |
|---|---|---|---|
| A preset | the preset name, e.g. `tableau` | `preset` | The library's `tokens.css`, copied verbatim |
| Described in words | `custom` | `described` | The default preset with generated values, same names |
| The user's file | `custom` | `file` | The default preset with values mapped from their file, same names |
| An app made before tokens existed | `none` | | No token file. Styled from the user's description |

An older `DESIGN.md` may say `Design system: tableau-default` with `Tokens source: tableau`. Read those as `tableau` and `preset`.
