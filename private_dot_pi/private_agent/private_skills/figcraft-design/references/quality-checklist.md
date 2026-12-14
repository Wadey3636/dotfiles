# FigCraft review checklist

Apply checks appropriate to the user's scope. Do not claim checks you did not perform.

## Product and appearance

- Does the design address the brief, intended users, and requested flow?
- Is hierarchy clear, with consistent alignment, spacing, typography, and visual density?
- Are only general design principles borrowed from inspiration? Check that no reference logos, brand/product names, slogans, branded copy, mascots, proprietary imagery, or distinctive brand-identifying treatments remain—including in imported assets and placeholder content. Use the user's approved identity or neutral placeholders, not lookalike branding.
- Are text, icons, and controls legible? Check contrast where feasible; do not claim accessibility compliance from appearance alone.
- Are required empty, loading, error, success, disabled, and focus states represented where requested?

## Layout and structure

- Inspect actual bounds and rendered pixels for clipping, overlap, unexpected overflow, and off-screen content.
- Test specified viewport widths and realistic long content where relevant. Do not resize approved screens destructively merely to test them; use copies/checkpoints when needed.
- Confirm meaningful names and hierarchy, deliberate auto-layout sizing, and no unnecessary nesting.
- Confirm component relationships, overrides, style links, and variable bindings survived edits.
- Check fonts and line wrapping, including after save/reopen or import if those operations were part of the task.

## Central color system

- Confirm UI colors use semantic variables aliased to the shared palette, with intentional literal exceptions documented. Audit actual binding metadata, including relevant text ranges, paint slots, gradient stops, effects, and style fields—not just matching rendered hex values.
- Run the reversible palette propagation check in `color-system.md` in this reference directory on a checkpoint/safe copy. Verify representative components and screens update, independent roles remain independent, and the original value is restored. If not run, explicitly mark propagation untested.
- For each requested theme, inspect/render parent mode switching, inherited descendants, intentional overrides, and foreground/background contrast. Restore the intended final mode. Do not claim cross-file live synchronization from document-local variables.
- Explain which collection/variables to edit for a global palette change, which semantic aliases control individual roles, and where to switch theme modes.

## Deliverables

- Confirm saved screenshots, previews, inspection dumps, downloads, and temporary exports are under `<project-root>/.figcraft/artifacts/` (or the explicitly configured artifact folder), not scattered in the project root. Verify actual returned/written paths, report any output-path limitations, and leave pre-existing files untouched.

- Compare before/after images for significant changes where feasible.
- Confirm the intended canonical document was edited and saved back to the same established `.figcraft` path, rather than creating another working version. Verify any recoverable backups were saved in the dedicated `backups/` folder (or user-specified backup location), and that a save-copy/Save As did not leave the backup as the active working document. Save requested exports to their stated paths.
- Preserve originals and record unresolved import/export warnings. Figma round-trip fidelity must be tested, not assumed.
- Summarize changes, actual validation, and remaining limitations.
