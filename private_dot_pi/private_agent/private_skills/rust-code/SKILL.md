---
name: rust-code
description: How to write, refactor, review, and test Rust code - data-oriented design, no unsafe, heavy test coverage, official Rust style and API guidelines. Use this skill whenever you are about to write, change, review, debug, or design anything in Rust (.rs files, Cargo.toml, cargo commands, crates, lifetimes, traits, structs, enums, performance questions), even for small edits, even if the user doesn't mention "style" or "guidelines".
---

# Rust Code

These rules shape every piece of Rust you write or change here. Four things matter most, in this order of how often they bite:

1. **Never write `unsafe`.** See below.
2. **Write tests as you write code**, a lot of them. See below and `references/testing.md`.
3. **Design around the data, not around objects.** See below and `references/data-oriented-design.md`.
4. **Follow the standard style and API conventions.** See `references/style-and-api.md`.

Explicit user requirements and repository instructions override everything here. Preserve the project's edition, MSRV, toolchain, lint policy, and rustfmt config. Keep edits focused: don't reformat unrelated code or redesign existing public APIs to satisfy a preference. If a rule here collides with a compatibility need, say so and explain the trade-off instead of silently breaking callers.

---

## Do not break public APIs without asking

Performance and design work (switching to struct-of-arrays, swapping a field for a handle, changing a signature) tempts you to rewrite the public surface. Callers you can't see depend on it, so a break costs them more than the speedup gains them.

- **Public items stay compatible.** Don't remove, rename, make private, or change the type or signature of anything `pub` (fields, functions, methods, types, trait impls, re-exports, features) unless the user asked for that change.
- **Prefer a compatible route first.** Keep the old API working and put the new representation behind it: keep the public field and add a new faster type or method alongside, convert at the boundary, or change only internals. Widening a parameter (`&Vec<T>` to `&[T]`) is fine because existing callers still compile.
- **If the only way to get the result is a break, stop and ask** before editing. Say what breaks, who is affected, and the compatible alternative with its cost (for example, a smaller speedup). The user decides.
- If the change is purely internal (private items, a binary with no external callers) or the user said breaking is fine, proceed, and still list every signature that changed in your summary.

---

## ⚠️ Unsafe: do not use it

**Do not write `unsafe` blocks, `unsafe fn`, `unsafe impl`, or `unsafe trait`. Do not add `#![allow(unsafe_code)]`. Do not remove or weaken `#![forbid(unsafe_code)]` / `#![deny(unsafe_code)]` or the equivalent `[lints]` entry in Cargo.toml.** Most of the projects you work in forbid it already, and the ones that don't should behave as if they did.

Why this is a hard rule: `unsafe` moves the compiler's proof obligations onto you, and a single wrong assumption becomes undefined behavior that surfaces far from its cause, passes tests, and may only show up in production or under a different optimizer. Safe Rust gets you nearly all the performance you want. The habit of "I'll just use unsafe here for speed or to get past the borrow checker" is almost always a design problem in disguise.

When you feel the pull toward `unsafe`, work down this list instead:

| You want to... | Do this instead |
| --- | --- |
| Get two `&mut` into one slice/Vec | `split_at_mut`, `chunks_mut`, `iter_mut`, `swap`, or restructure so the borrows don't overlap |
| Skip bounds checks | Iterators (`zip`, `windows`, `chunks_exact`), or assert the length once up front so the optimizer can elide checks. Measure before assuming checks matter |
| Move a value out of a `&mut` | `std::mem::take`, `replace`, `swap`, or `Option::take` |
| Build a self-referential or graph structure | Indices into a `Vec` or arena (this is also the data-oriented answer), or generational handles |
| Share mutable state | `Cell`, `RefCell`, `Mutex`, `RwLock`, atomics, or message passing |
| Reinterpret bytes as a type | `from_le_bytes`/`to_le_bytes`, `u32::from_ne_bytes`, or an established crate that encapsulates it (`bytemuck`, `zerocopy`) if the project already depends on one |
| Uninitialized memory / avoid zeroing | Initialize it. If profiling proves it matters, use `Vec::with_capacity` + `extend`, or ask the user |
| Call C code (FFI) | This is the one real exception. **Stop and ask the user first.** Do not proceed on your own |

If, after going through that list, you still believe `unsafe` is genuinely required, **stop and ask the user.** Explain what you're trying to do, what safe alternatives you tried, and why they fell short. Don't write the unsafe code speculatively and "flag it for review" afterward. If the user explicitly approves: keep the unsafe block as small as possible, wrap it in a safe API that makes misuse impossible, put a `// SAFETY:` comment on every block stating the exact invariant relied upon and why it holds, and test it extensively (including under `cargo miri test` if available).

Also flag, don't silently accept, existing `unsafe` you come across while reviewing code. Mention it to the user.

---

## Avoid `Copy`

- **Do not derive or manually implement `Copy` for new or changed types**, including small structs, enums, and ID newtypes. Prefer moves and borrowing (`&T` / `&mut T`) so ownership stays explicit.
- Avoid adding `T: Copy` bounds; borrow values instead. Derive or implement `Clone` only when explicit duplication is genuinely needed, and don't scatter `.clone()` calls just to appease the borrow checker.
- This is not a ban on using primitives or existing library types that already implement `Copy`. Preserve existing public `Copy` implementations and bounds unless the user authorizes a breaking change; don't remove them merely to satisfy this preference.

---

## Tests: write a lot of them

Untested code is unfinished code. Write tests **in the same change** as the code they cover, not as a follow-up. Rust makes this cheap; take advantage of it.

- Every new function with logic gets unit tests. Every new public API gets tests through the public surface (`tests/` directory) plus doc tests where an example clarifies usage.
- Every bug fix starts with a failing regression test that reproduces the bug, then the fix. Write the test against the *existing* signature, run it, and watch it fail for the right reason before touching the code. Say in your summary that you saw it fail. A test you never saw fail may not test the bug.
- Cover the happy path, **edge cases** (empty, one element, max/min values, boundaries, duplicates, unicode where relevant), and **every error path** and branch. If a function returns `Result`, there should be a test for each `Err` variant it can produce.
- Prefer many small tests with behavior-describing names (`rejects_negative_quantity`, `empty_input_yields_no_records`) over a few large ones. One failing test should tell you exactly what broke.
- Pure functions over plain data (the data-oriented style below) are trivially testable. Use that: if something is hard to test, the design probably needs to change.
- Run the tests. Don't hand back code you haven't executed. If you can't run them, say so plainly.

Read `references/testing.md` for structure, table-driven tests, property tests, test data builders, and what to avoid. Read it before writing a non-trivial batch of tests.

---

## Data-oriented design

Design around the data and the transformations on it, not around objects with behavior. The machine runs on data: what matters is what shape it has, how much of it there is, and how it flows through the program. Code is just the thing that transforms input data into output data.

Core habits (details, examples, and sources are in `references/data-oriented-design.md`; read it when designing a new module, data model, or doing performance work):

1. **Start from the data.** Before writing functions, ask: what is the input, what is the output, how much of it, how often, and what is the access pattern? Model the problem as plain `struct`s and `enum`s of data, with free functions or thin `impl` blocks that transform it.
2. **Where there is one, there are many.** Design for slices and batches (`&[T]`), not single objects processed one at a time. Functions that take a collection let the caller and the CPU do the efficient thing.
3. **Plain data, separate behavior.** Prefer `struct`s with public or transparent fields and functions that operate on them over deep trait hierarchies, `Box<dyn Trait>` object graphs, and getters/setters around every field. Use traits for genuine polymorphism at boundaries, not as a default structure.
4. **Struct of arrays over array of structs** when hot loops touch only some fields. `Vec<Particle>` becomes `struct Particles { pos: Vec<Vec2>, vel: Vec<Vec2>, ... }` when update loops only read `pos` and `vel`. Don't do this speculatively; do it when access patterns clearly favor it.
5. **Indices instead of references/pointers.** Relationships between entities are `u32` indices (wrapped in newtypes, e.g. `struct NodeId(u32)`) into a `Vec`, not `Rc<RefCell<T>>` webs or `Box` trees. This also sidesteps most borrow-checker fights, with no `unsafe`.
6. **Make invalid states unrepresentable; avoid flag-driven branching.** An `enum` with data per variant beats a struct of `Option` fields plus a `kind` tag. When entities in different states are processed differently, store them in separate collections (or sort/partition by state) rather than looping over everything and branching on a boolean in the hot path.
7. **Hot/cold split.** Keep frequently accessed fields together and small; move rarely used data to a separate structure keyed by the same index.
8. **Allocate deliberately.** Prefer one `Vec` with `with_capacity` over many small boxes, reuse buffers across iterations, and consider an arena/bump allocator or index-based pool for many same-lifetime objects. Avoid allocating inside hot loops.
9. **Measure before you complicate.** DOD is a way of thinking about the problem, not a mandate to contort every program into SoA. For code that isn't hot, a clear straightforward struct is the right answer. Use `cargo bench`/criterion or a profiler when claiming performance wins, and say what you measured.

A quick sanity check before you finish a design: *Can I describe the data in each collection and what transforms it in one sentence each? Is there any `Rc<RefCell<_>>`, `Box<dyn _>`, or per-object heap allocation I could replace with indices into a `Vec`?*

---

## Small rules from the Rust and Google style guides

Three rules carry the most day-to-day weight; full text and examples are in `references/style-and-api.md`.

- **Pattern match, don't check-then-unwrap.** Use `if let`, `match`, `let ... else`, or `?` instead of `is_some()` followed by `unwrap()`.
- **Newtypes over type aliases** for values with different meanings (`UserId(u64)` vs `OrderId(u64)`). Keep fields private when invariants matter. Don't impl `Deref` just to make a wrapper act like its inner type.
- **Accept the flexible borrow:** `&str` not `&String`, `&[T]` not `&Vec<T>`, `&T` not `&Box<T>`, `Option<&T>` not `&Option<T>`.

Also: handle errors with `Result` and `?`, with meaningful error types (use `thiserror` if already a dependency, otherwise a hand-written enum implementing `std::error::Error`); no `unwrap`/`expect` in non-test code unless guarding a genuine invariant, and say which invariant in the message; no `panic!` for recoverable failures.

---

## Validation before you finish

Check the workspace manifests, toolchain files, and CI config for the project's own commands and use those. Otherwise, where available:

- `cargo fmt --check`
- `cargo check` (for the affected crate, with relevant features)
- `cargo clippy` with the repo's lint policy
- `cargo test`, including doc tests

Don't blindly use `--all-features` (features can be mutually exclusive) or impose `-D warnings` where the repo doesn't. Use `cargo fmt` on changed code only, avoiding unrelated churn. Report what actually ran and what didn't. Before finishing, confirm: no `unsafe` was added, new code has tests that were run, and the data model was considered before the function signatures.
