# Layering and design-system practices

- Create clearly named top-level frames for screens and meaningful states. Use names such as `Settings / Desktop` rather than generic numbered frames.
- Nest by meaningful UI regions: navigation, page header, main content, sections, forms, and actions. Each wrapper should serve layout, semantics, reuse, or interaction; avoid gratuitous nesting.
- Use descriptive role-based layer names, such as `Primary action`, `Profile form`, and `Account navigation`.
- Prefer auto layout for flowing content. Set direction, gap, padding, alignment, and hug/fill/fixed sizing deliberately. Use grid when it suits the content.
- Use absolute positioning intentionally for overlays, badges, and decoration, not as the default for all content.
- Make reusable components for repeated UI. Use variants for meaningful states and preserve instance relationships and overrides.
- Use a central variable-driven color scheme; read `color-system.md` in this reference directory. Bind UI to semantic aliases of global palette variables, not repeated literals. Keep named typography/effect styles where useful, with variable-bound color fields where supported. Inspect bindings before editing: setting literal values can unlink styles or variables.
- Keep text editable and use available fonts. Check missing fonts and text metrics rather than assuming another machine has the same font set.
- Use the project's spacing scale. If none exists, propose a small consistent scale rather than introducing arbitrary values everywhere.
- Auto layout is not proof of responsiveness. Test requested widths, long copy, wrapping, and min/max constraints.
- Discover current command and property schemas through MCP. Do not guess IDs or silently flatten structures to work around errors.

## Researched Figma practices

Apply these principles using FigCraft's discovered capabilities, not assumed Figma feature parity:

- Use hug contents for content-sized auto-layout frames, fill container for children that should use available space, and fixed/min/max sizing intentionally. Avoid fixed-height text boxes when content should grow. Test long labels rather than treating auto layout as proof of resilience. [Figma: Guide to auto layout](https://help.figma.com/hc/en-us/articles/360040451373-Guide-to-auto-layout-in-Figma).
- Turn repeated patterns into components once they recur across screens. Nest reusable building blocks where it reduces maintenance; do not let premature componentization block exploration. Preserve consistent text-layer names when swapping related components to help retain overrides, and verify actual FigCraft behavior. Organize library components with meaningful pages/frames and usage descriptions. [Figma: Components, styles, and shared libraries](https://www.figma.com/best-practices/components-styles-and-shared-libraries/).
- Use variables for shared values, aliases, and theme modes; use styles for reusable composite properties. Do not create duplicate components solely for color themes. Prefer the newer variables guidance over older component-based theming examples. [Figma: Tokens, variables, and styles](https://help.figma.com/hc/en-us/articles/18490793776023-Update-1-Tokens-variables-and-styles).

The hierarchy below is a skill example, not a Figma-mandated structure.

Example hierarchy:

```text
Settings / Desktop
├── Navigation
│   ├── Brand
│   ├── Navigation items
│   └── Account menu
└── Main content
    ├── Page header
    ├── Profile section
    │   ├── Section heading
    │   └── Profile form
    └── Save actions
```
