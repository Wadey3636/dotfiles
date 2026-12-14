# Central color system: variables, aliases, and modes

Read this before creating UI colors, recoloring a design, or changing themes. The default is a small, editable, document-wide color system, not repeated literal fills. Reuse the project's existing token architecture before introducing another one.

## Architecture

Use this dependency direction (adapt names to the project):

```text
Palette primitives → Semantic color tokens → Optional component tokens → Bound UI properties
brand/600             action/primary          button/primary/background   button fill
neutral/950           text/primary                                        text fill
```

- **Primitives / global palette:** literal color values in a collection such as `Palette`. Use descriptive hue/scale names such as `brand/600`, `neutral/50`, and `red/600`. Only add values the design needs; do not generate a huge speculative ramp.
- **Semantic colors:** a collection such as `Theme` with role-based names. Alias these variables to primitives rather than copying their resolved hex values. Bind UI to semantic tokens, not directly to primitives. Identical current colors do not imply identical roles: `text/primary` and `border/default` must remain independently adjustable.
- **Component tokens:** add an intermediate alias only when a component needs independent control or an existing system requires it. Do not create a token per layer.
- **Modes:** start with one default mode. Add Light/Dark or brand modes only when required. Keep semantic token names unchanged between modes; change their aliases. Keep independent axes in separate collections when needed rather than generating every theme/brand combination.
- **Scope:** “global” here means shared throughout the document through bindings, not an automatically synchronized global variable across files. Cross-file library changes require the supported publish/update workflow and user permission; do not promise instant cross-file propagation.

Suggested roles, only as needed:

| Group | Example semantic tokens |
| --- | --- |
| Surfaces | `surface/canvas`, `surface/default`, `surface/raised` |
| Content | `text/primary`, `text/secondary`, `text/on-action`, `icon/default` |
| Borders | `border/default`, `border/subtle`, `border/focus` |
| Actions | `action/primary`, `action/primary-hover`, `action/disabled` |
| Feedback | `status/error`, `status/success`, `status/warning` |

Choose foreground/background pairs together and check contrast in every requested mode. Do not assume reversing a neutral ramp produces an accessible dark theme. Do not rely on color alone for state communication.

## Inspect and migrate safely

1. List existing variables, collections, modes, styles, and bindings. Inspect the target layers/components and their effective mode overrides. Reuse compatible tokens and library links; avoid duplicate collections or ambiguous names.
2. Audit colors by **usage**, not just equal hex values. Establish a small role-to-token map before binding or migrating. Preserve intended state differences, alpha, gradients, and multi-paint ordering.
3. Create only missing primitives and semantic variables. Add descriptions explaining intended usage; use property scopes where supported and discover actual scope IDs rather than guessing them. Scopes help selection but are not an audit of every binding.
4. Bind semantic variables to UI fills, text fills, strokes, gradient stops, and effect colors as appropriate and supported. Inspect styled text ranges separately; a layer's first fill does not prove every range is covered.
5. Keep useful existing paint/effect styles: where supported, bind their internal color fields to variables instead of replacing the style. A style can package several paints/effects; a color variable is not a replacement for that composite structure. Inspect after any binding operation that may replace a style.
6. Do not recolor logos, photos, illustrations, data visualizations, or imported artwork indiscriminately. Record intentional literal-color exceptions. Explain scope and impact before modifying shared styles/components outside the requested work.

## FigCraft tool mapping

These command IDs and parameter summaries were verified against the live `figcraft_list_commands` response when this reference was written. Re-discover them each session; this is not a substitute for current schemas. Use MCP's discovered command runner/batch interface, not invented tools or Figma plugin APIs. Prefer returned IDs over ambiguous names.

| Task | Discovered FigCraft command |
| --- | --- |
| Inspect color system | `variable.list` `{}` plus document/node inspection for bindings |
| Create collection | `variable.createCollection` `{name, modes? [names]}` |
| Create typed variable | `variable.create` `{collection, name, type: color, value | values {modeName: value}}` |
| Set value or alias | `variable.set` `{variable, mode?, value}` or `{variable, mode?, alias: variable}`; same type, no loops |
| Bind node property | `variable.bind` `{ids?, field, variable}`; `fill`/`stroke` mean first paint; indexed fields include `fills/<i>/color`, `strokes/<i>/color`, `fills/<i>/stops/<j>/color`, `effects/<i>/color` |
| Bind a style field | `style.bind` `{style, field, variable}`; inspect the style and supported fields first |
| Add a theme mode | `variable.addMode` `{collection, name, from?}` |
| Choose/inherit mode | `variable.setMode` `{ids? (frames/page), collection, mode}`; `mode: null` means Auto/inherit |
| Document/scopes | `variable.update` `{variable, description?, scopes?}` |
| Optional token handoff | `variable.export` `{collections?, format?: json|css, path?}`; only write an authorized output path |

Inspect accepted color-value encoding before creating literals. Do not guess RGB ranges, alpha encoding, scope identifiers, or nested alias formats. Explicitly target IDs when editing rather than depending on stale selection. If a required capability is missing, report it and agree on a fallback; duplicated hex values or flattened imagery are not equivalent to a live variable system.

## On-the-fly changes

- To change a palette color everywhere that intentionally references it, edit its primitive once with `variable.set`. To change one role without affecting unrelated roles, change that semantic token's alias instead.
- To switch an entire screen/page theme, set its `Theme` collection mode at the highest appropriate frame/page. Leave descendants on Auto/inherit unless they intentionally depict another theme. Check nested overrides when part of a screen refuses to switch.
- Do not manually repaint layers, detach variable bindings, duplicate screens, or create theme-only component variants just to switch color themes. Structural/state variants remain useful independently of theme modes.
- At handoff, identify the exact collection, palette variables, semantic aliases, and mode target used for recoloring. A swatch sheet may help people find tokens, but is not a substitute for bindings.

## Verify the central control actually works

On a checkpoint or safe copy, record a primitive's original value, temporarily change it to a distinctive value, then inspect resolved colors and render representative bound surfaces/text/components across the requested scope. Confirm intentionally independent roles remain unchanged. Restore the exact original value (and aliases, if changed); do not rely on blind undo after unrelated edits. Verify restoration before saving the final deliverable.

For multiple modes, switch the parent frame/page, inspect/render each requested mode, check descendant inheritance and contrast, and restore the intended final mode. Audit for unintended literal-color stragglers, unresolved aliases, lost style/instance links, and accidental component overrides. If a live propagation test cannot be performed, report bindings inspected and the untested behavior explicitly.

## Research basis

Primary Figma sources were fetched and read for this update. The token names above, collection split, and verification procedure are this skill's practical defaults, not universal Figma requirements. Figma documentation establishes the design principles; live FigCraft command discovery establishes implementation support. Recheck both when behavior changes.

- [Update 1: Tokens, variables, and styles](https://help.figma.com/hc/en-us/articles/18490793776023-Update-1-Tokens-variables-and-styles): primitives/global tokens, semantic aliases, optional component tokens, role-based naming, theme modes, and combining styles with variables.
- [Create and manage variables and collections](https://help.figma.com/hc/en-us/articles/15145852043927-Create-and-manage-variables-and-collections): same-type aliases, collections/groups, descriptions, scopes, and code syntax.
- [Modes for variables](https://help.figma.com/hc/en-us/articles/15343816063383-Modes-for-variables): mode values, parent inheritance, explicit overrides, and collection defaults.
