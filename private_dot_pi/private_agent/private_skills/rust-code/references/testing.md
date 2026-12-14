# Testing Rust Code

Read before writing a non-trivial batch of tests. The goal: a failing test points straight at the broken behavior, and the suite is cheap enough that you actually run it.

## Contents
- Where tests live
- What to cover
- Table-driven tests
- Property-based tests
- Error-path testing
- Test data and builders
- Doc tests
- Things to avoid
- Workflow

## Where tests live

| Kind | Location | Tests |
| --- | --- | --- |
| Unit | `#[cfg(test)] mod tests { use super::*; ... }` at the bottom of the same file | Individual functions, including private ones |
| Integration | `tests/*.rs` | The crate through its public API only, the way a user sees it |
| Doc tests | `///` examples | Public API usage; they double as documentation and are compiled and run by `cargo test` |
| Benchmarks | `benches/` | Performance claims (criterion if the project uses it) |

Prefer testing through the narrowest meaningful interface. Private-function unit tests are fine for tricky logic, but if a behavior is only tested via internals, a refactor will break tests without changing behavior; add a public-API test for the behavior too.

## What to cover

For every function or type you add, check each of these and write a test for the ones that apply:

- **Happy path**: typical inputs produce the expected output.
- **Boundaries**: empty, single element, exactly at capacity/limit, one past it, zero, `MIN`/`MAX`, negative, off-by-one positions.
- **Every error variant** the function can return, and every `None` path.
- **Every branch** of a `match` or `if` chain with real logic.
- **Duplicates, ordering, and ties** in anything sorted, deduplicated, or keyed.
- **Unicode and odd text** (multibyte characters, empty string, whitespace-only) for string handling.
- **State invariants** for data structures: after every operation, the invariant still holds (e.g. all SoA vectors have equal length; no handle points past the end). Put the invariant in a `fn check_invariants(&self)` used by tests.
- **Round trips**: `decode(encode(x)) == x`, `parse(display(x)) == x`.
- **Regression**: every bug gets a test that failed before the fix.

Data-oriented code makes this easy: functions that take `&[T]` and return values need no mocks and no setup. Construct the data literally and assert on the result.

## Table-driven tests

Collapse many similar cases into one test, with a message that identifies the failing row:

```rust
#[test]
fn parses_durations() {
    let cases = [
        ("1s", Ok(Duration::from_secs(1))),
        ("250ms", Ok(Duration::from_millis(250))),
        ("", Err(ParseError::Empty)),
        ("5", Err(ParseError::MissingUnit)),
        ("-1s", Err(ParseError::Negative)),
    ];
    for (input, expected) in cases {
        assert_eq!(parse_duration(input), expected, "input: {input:?}");
    }
}
```

Use `assert_eq!` (not `assert!(a == b)`) so failures print both sides. Always include the input in the failure message when looping.

## Property-based tests

For logic with a clear invariant, a property test explores far more inputs than hand-written cases. Use `proptest` or `quickcheck` **only if the project already depends on it** (as a dev-dependency); otherwise ask before adding one, or write a deterministic loop over a small generated set.

```rust
proptest! {
    #[test]
    fn sort_is_idempotent(mut v: Vec<i32>) {
        sort_records(&mut v);
        let once = v.clone();
        sort_records(&mut v);
        prop_assert_eq!(v, once);
    }

    #[test]
    fn encode_decode_roundtrip(x: Message) {
        prop_assert_eq!(decode(&encode(&x))?, x);
    }
}
```

Good properties: round trips, idempotence, "output length equals input length", "result is sorted", "never panics on arbitrary input", agreement with a slow but obviously correct reference implementation (a great way to test an optimized SoA/batch version against a naive one).

## Error-path testing

```rust
#[test]
fn rejects_negative_quantity() {
    let err = Order::new(-1).unwrap_err();
    assert_eq!(err, OrderError::NegativeQuantity(-1));
}

#[test]
#[should_panic(expected = "index out of range")]
fn get_panics_on_stale_handle() { ... }
```

Assert on the specific error, not just `is_err()`. Use `#[should_panic(expected = "...")]` with a message when a function documents a panic. For fallible setup, tests may return `Result`:

```rust
#[test]
fn loads_config() -> Result<(), Box<dyn std::error::Error>> {
    let cfg = Config::from_str("name = \"x\"")?;
    assert_eq!(cfg.name, "x");
    Ok(())
}
```

`unwrap()`/`expect()` in test code is fine and idiomatic; a panic is a failed test.

## Test data and builders

When constructing realistic values is verbose, write a small helper in the test module:

```rust
fn invoice(cents: i64, status: Status) -> Invoice {
    Invoice { id: InvoiceId(0), cents, status }
}
```

Keep test data minimal and visible in the test, so a reader sees why the expected value is what it is. Avoid giant shared fixtures that obscure which fields matter. Don't use random data without a fixed seed. Don't depend on wall-clock time, the network, or the real filesystem (use `tempfile` if already a dependency, or pass `impl Read`/`&str` into the function so tests can feed it data directly; that's also better design).

## Doc tests

Public items get an example that compiles and asserts something:

```rust
/// Returns the total of all unpaid invoices, in cents.
///
/// # Examples
/// ```
/// # use billing::{total_outstanding, Invoice, Status};
/// assert_eq!(total_outstanding(&[]), 0);
/// ```
```

Use `?` with a hidden `# Ok::<(), Error>(())` line for fallible examples instead of `unwrap()`. Document `# Errors` and `# Panics` sections and test what they promise.

## Things to avoid

- Tests that assert nothing, or only that code doesn't crash, when a result can be checked.
- Asserting on the entire `Debug` string or on incidental ordering/formatting that isn't part of the contract.
- Tests coupled to implementation details (call counts, private field layout) that break on harmless refactors.
- `#[ignore]` to silence a failing test. Fix it or delete it and say why.
- Sleeping in tests. Inject time or use channels/barriers.
- Shared global state between tests; tests run in parallel by default.
- Weakening or deleting an existing test to make a change pass, unless the old expectation was genuinely wrong. If so, say that explicitly.
- Mocking frameworks as a first resort. Pass data or a small trait/closure instead.

## Workflow

1. Write the data types and function signatures.
2. Write tests for behavior (including edge and error cases) *alongside* the implementation, ideally first for bug fixes.
3. Run `cargo test` (plus `cargo test --doc` if only doc tests changed). Read the failures; don't just rerun.
4. Before finishing, scan your function bodies: is there a branch, error return, or boundary that no test exercises? Add one.
5. If the project has `cargo llvm-cov`, `tarpaulin`, or `cargo miri` configured, use them to find untested lines. Don't add them on your own.
6. Report how many tests you added and what ran.
