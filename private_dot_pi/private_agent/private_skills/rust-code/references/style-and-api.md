# Rust Style and API Guidelines

Working summary of the official guides plus selected Google Rust rules. It is not a replacement for the linked sources; consult them for public APIs, macros, and unusual formatting decisions. If web access is unavailable, use this summary and disclose material uncertainty rather than inventing source requirements.

## Contents
- Sources and precedence
- Formatting
- Pattern matching over check-then-unwrap
- Newtypes
- Flexible references
- API design checklist

## Sources and precedence

- [Official Rust Style Guide](https://doc.rust-lang.org/nightly/style-guide/): formatting and source conventions.
- [Rust API Guidelines](https://rust-lang.github.io/api-guidelines/) and [checklist](https://rust-lang.github.io/api-guidelines/checklist.html): API design, naming, interoperability, documentation, type safety. Apply to internal APIs too, without library-publication ceremony on application code.
- Only these sections of [Google's Rust Style Guide](https://google.github.io/styleguide/rustguide.html): [pattern matching](https://google.github.io/styleguide/rustguide.html#prefer-pattern-matching-over-check-then-unwrap), [newtypes](https://google.github.io/styleguide/rustguide.html#newtypes-versus-type-aliases), [flexible immutable references](https://google.github.io/styleguide/rustguide.html#accept-flexible-references-for-immutable-data). Don't import Google's other policies by implication.

Task requirements and repository instructions take precedence. The nightly doc URL does not require a nightly compiler or unstable rustfmt options. When guidance conflicts with compatibility, explain the trade-off.

## Formatting

Use the repository's formatter and config. By default, follow rustfmt: four-space indent, 100-character max width, block indentation (not visual alignment), trailing commas in multiline lists. Let rustfmt decide layout.

Use `//` comments and `///` item docs; `//!` for module/crate docs. Put docs before attributes. Write comments as sentences; wrap comment-only text at 80 characters (excluding indentation) or the line-width limit, whichever is smaller. Don't change literals to meet a width rule. Don't add `#[rustfmt::skip]`, change formatter settings, or upgrade the toolchain to force a layout.

## Prefer pattern matching over check-then-unwrap

Put the success variant in the control flow instead of testing `is_some()`/`is_ok()` then calling `unwrap()`/`expect()`. Use `if let`, `match`, `let ... else` (mind MSRV), or `?` when propagating.

```rust
// Prefer: the pattern proves the value exists.
if let Some(value) = option {
    use_value(value);
}

// Avoid: the link between the check and the unwrap is implicit.
if option.is_some() {
    use_value(option.unwrap());
}

// let-else for early exit:
let Some(user) = users.get(id) else {
    return Err(Error::UnknownUser(id));
};
```

Preserve ownership and error behavior: use `as_ref()`/`as_mut()` to borrow rather than consume. This targets check-then-unwrap; it isn't a ban on justified invariant assertions or test asserts.

## Newtypes for meaningful distinctions

Prefer a newtype over a type alias when values have different meaning, are easy to confuse, need their own API, or should hide a representation that may change. An alias is only another name for the same type and prevents nothing.

```rust
#[derive(Debug, PartialEq, Eq, Hash)]
struct UserId(u64);

#[derive(Debug, PartialEq, Eq, Hash)]
struct OrderId(u64);
```

Keep fields private when construction enforces invariants or the representation should stay changeable (for plain ids with no invariant, a public field is fine). Provide purposeful constructors, accessors, and conversions: `TryFrom` for fallible validation, `From` for infallible. Don't expose mutation that bypasses validation. Derive only semantically appropriate traits. Don't implement `Deref` merely to make a wrapper act like its inner primitive. Use aliases when shorthand is all you need and interchange is intentional. Don't wrap every primitive mechanically.

## Flexible references for immutable data

When you only read the data, accept the borrowed form, not the owning container:

| Prefer | Instead of |
| --- | --- |
| `&T` | `&Box<T>` |
| `&[T]` | `&Vec<T>` |
| `&str` | `&String` |
| `Option<&T>` | `&Option<T>` |

Callers holding `Option<T>` can pass `.as_ref()` without moving or cloning. Keep a container reference when its identity or capabilities are part of the contract. This doesn't apply to mutable collection APIs (`&mut Vec<T>` is right when you push), ownership-taking APIs, or trait-mandated signatures. Use generic bounds like `AsRef<Path>` where they add real caller flexibility, not reflexively.

## API design checklist

For changed APIs, apply the relevant Rust API Guidelines:

- **Naming:** Rust casing; `as_` cheap borrowed conversion, `to_` potentially expensive, `into_` consuming; avoid needless `get_` prefixes; follow `iter`/`iter_mut`/`into_iter`.
- **Interoperability:** implement standard traits instead of parallel custom methods. Public types get a useful, nonempty `Debug` that doesn't leak secrets. Don't add dependencies or misleading trait semantics just to tick a box.
- **Errors and contracts:** validate input at boundaries. Return meaningful errors for recoverable failures; error types implement `std::error::Error` and expose causes. Document error and panic conditions. Destructors must not fail.
- **Predictability:** inherent associated constructors/methods when there's a clear receiver; return values, not out-parameters (batch APIs that fill a caller-provided buffer for reuse are the deliberate exception, see the DOD reference); unsurprising conversions and operators; reserve `Deref`/`DerefMut` for smart pointers.
- **Flexibility:** let callers control ownership and copying; general parameters without needless generic complexity; keep traits object-safe when trait objects are an intended use.
- **Type safety:** encode choices in types, not ambiguous `bool` arguments; builders for complex construction; make invalid states unrepresentable where practical.
- **Evolution:** keep representation private where needed; seal traits if downstream impls would block evolution; avoid redundant bounds on data structures; treat public signatures, trait impls, and dependencies as compatibility commitments.
- **Documentation:** document public contracts with runnable rustdoc examples (use `?` for fallible ones); link related items; for crate-level work consult the full checklist for metadata, features, and release notes. Don't invent metadata or change licensing.

Note: some of these (private fields, getters, builders) pull against the plain-data bias in the DOD reference. Resolve it by purpose: types with real invariants or a public, stable API get encapsulation; internal plain-data records don't need it.
