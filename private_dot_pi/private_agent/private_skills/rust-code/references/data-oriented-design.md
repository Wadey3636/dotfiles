# Data-Oriented Design in Rust

Read this when designing a new module or data model, restructuring existing code, or doing performance work. It expands the nine habits in SKILL.md with reasoning and Rust-specific examples.

## Contents
- The idea in one paragraph
- Principles (with sources)
- Patterns in safe Rust: SoA, handles, arenas, hot/cold, enums, batching
- Anti-patterns
- When not to bother
- Further reading

## The idea in one paragraph

All programs transform data. DOD starts by asking what the data is, how much there is, and what happens to it, then builds code to match, instead of starting from a model of "things" with behaviors and hoping the hardware cooperates. Modern CPUs are fast at arithmetic and slow at waiting for memory, so the layout and access pattern of data usually dominates runtime. A design that keeps related data contiguous, processes it in bulk, and avoids pointer-chasing is faster *and*, as a side effect, simpler to test and reason about, because it is mostly plain data and functions.

## Principles (with sources)

These come from the DOD community; paraphrased, not quoted.

- **The data is the problem; the code is the solution to the data.** If you don't understand the data (types, ranges, sizes, frequency, access pattern), you don't understand the problem. (Mike Acton, "Data-Oriented Design and C++", CppCon 2014.)
- **Where there is one, there are many.** You almost never process exactly one of something. Design the API around the batch; a single item is just a batch of one. (Acton, same talk.)
- **Different hardware, different problem.** Solve for the actual machine and workload, not for an idealized abstraction. Cache lines, memory bandwidth, and branch prediction are real. (Acton.)
- **Think in transformations.** A program is a pipeline: input data -> transform -> output data. Make each stage a function over plain data that you can test in isolation. (Richard Fabian, *Data-Oriented Design*, dataorienteddesign.com/dodbook.)
- **Relational thinking over object thinking.** Model data like database tables: rows in arrays, relations by ID/index, joins by lookup. Normalize to avoid storing state you can derive. (Fabian.)
- **Existence-based processing.** Instead of a boolean "is_active" checked in every loop, keep active things in their own collection; membership *is* the state. (Fabian.)
- **Encode state in position/structure, not flags.** Fewer branches, less data per item, and the hot loop only sees what it needs. (Andrew Kelley, "A Practical Guide to Applying Data-Oriented Design", Handmade Seattle 2021, applied to the Zig compiler.)
- **Shrink your data.** Smaller types and indices instead of 64-bit pointers (`u32` ids, `u8`/`u16` tags) mean more items per cache line. Kelley's talk shows large compiler speedups mostly from this. Measure it.
- **Measure.** Performance claims without a benchmark or profile are guesses. (The Rust Performance Book, Nicholas Nethercote, nnethercote.github.io/perf-book, covers profiling tools and Rust-specific tips such as type sizes, allocation reduction, and bounds-check effects.)

## Patterns in safe Rust

### Plain data plus functions

```rust
// Data: transparent, no hidden behavior, trivially constructed in tests.
pub struct Invoice {
    pub id: InvoiceId,
    pub cents: i64,
    pub status: Status,
}

pub enum Status { Draft, Sent { at: Timestamp }, Paid { at: Timestamp, method: Method } }

// Transformation: takes a batch, returns data. No `&mut self` hierarchy.
pub fn total_outstanding(invoices: &[Invoice]) -> i64 {
    invoices.iter()
        .filter(|i| matches!(i.status, Status::Sent { .. }))
        .map(|i| i.cents)
        .sum()
}
```

Contrast with `trait Billable { fn outstanding(&self) -> i64; }` implemented across a `Vec<Box<dyn Billable>>`: more indirection, scattered allocations, harder to construct in tests, and nothing gained unless you truly need open-ended extension.

### Struct of arrays (SoA)

Use when a hot loop touches a subset of fields across many items.

```rust
// Array of structs: the physics loop drags `name` and `health` through the cache for nothing.
struct Entity { pos: [f32; 2], vel: [f32; 2], name: String, health: u32 }
type World = Vec<Entity>;

// Struct of arrays: the loop reads exactly two tightly packed arrays.
#[derive(Default)]
struct World {
    pos: Vec<[f32; 2]>,
    vel: Vec<[f32; 2]>,
    // cold data, accessed rarely, same index:
    name: Vec<String>,
    health: Vec<u32>,
}

impl World {
    fn integrate(&mut self, dt: f32) {
        for (p, v) in self.pos.iter_mut().zip(&self.vel) {
            p[0] += v[0] * dt;
            p[1] += v[1] * dt;
        }
    }
}
```

Keep all vectors the same length and indexed identically; enforce it through a single `push`/`remove` method (the invariant lives in one place and gets one set of tests). Zipped iterators also let the compiler drop bounds checks and often auto-vectorize.

Borrowing tip: because each field is a separate `Vec`, you can borrow `&mut self.pos` and `&self.vel` simultaneously with no `unsafe` and no fighting the borrow checker, which is a bonus over `Vec<Entity>` helper methods taking `&mut self`.

### Typed handles instead of references

```rust
#[derive(PartialEq, Eq, Hash, Debug)]
pub struct NodeId(u32);

pub struct Graph {
    nodes: Vec<Node>,
}
pub struct Node { pub parent: Option<NodeId>, pub children: Vec<NodeId> /* or a range into a flat Vec */ }

impl Graph {
    pub fn get(&self, id: &NodeId) -> &Node { &self.nodes[id.0 as usize] }
}
```

Trees, graphs, and "objects that point at each other" become indices. No `Rc<RefCell<_>>`, no lifetimes spreading through every signature, trivially serializable, trivially testable, half the size of pointers.

If items get deleted and slots reused, add a generation counter to the handle (`struct Handle { index: u32, generation: u32 }`) so stale handles are detected instead of silently aliasing a new item. If the project already depends on `slotmap`, `generational-arena`, or `slab`, use it rather than hand-rolling; otherwise a small hand-written version is fine. Don't add a dependency without asking.

### Arenas and flat storage

For many objects with the same lifetime (an AST, a parse, a frame's worth of scratch data), store them in one `Vec` and refer by index, or use an arena crate the project already has. Benefits: one allocation, trivially freed all at once, cache-friendly traversal. For variable-length children, store them contiguously in a shared `Vec` and keep `(start, len)` ranges, instead of a `Vec<Vec<_>>` with one heap allocation per node.

Reuse buffers: hoist `Vec`/`String` allocations out of loops and call `clear()` instead of reallocating. Use `Vec::with_capacity` when you know the size.

### Hot/cold splitting

Put what the hot loop reads in a small struct (or its own array). Put the rest in a parallel structure keyed by the same index. Check with `std::mem::size_of::<T>()` (and a `const _: () = assert!(size_of::<T>() <= 16);` if size is a design constraint, which also documents it).

### Enums, sizes, and tags

- Use `enum` with per-variant data for sum types; the compiler tracks which fields are valid.
- An enum is as large as its biggest variant. If one variant is huge and rare, box that payload or move it to a side table so the common case stays small.
- Use `u8`/`u16`/`u32` for ids, counts, and tags where the range is known, wrapped in newtypes so they can't be mixed up. Use `NonZeroU32` for `Option<Id>` that's the same size as `u32`.
- Prefer `Option<Id>` / `Option<NonZeroU32>` over sentinel values like `-1` or `u32::MAX` in public APIs; inside a tight internal array a documented sentinel is acceptable if measured to matter.

### Batch APIs

```rust
// One at a time: per-call overhead, awkward to optimize, awkward to test in bulk.
fn score(user: &User) -> f32 { ... }

// Batch: the loop is inside, setup cost is paid once, output buffer is caller-controlled.
fn score_all(users: &[User], out: &mut Vec<f32>) { ... }
```

Provide the batch form as primary; add a single-item convenience wrapper only if callers need it.

### Process by state, not by flag

```rust
// Branch per item in the hot loop:
for e in &mut entities { if e.alive { update(e); } }

// Existence-based: dead things simply aren't in the list.
for e in &mut alive { update(e); }
```

Removal can use `swap_remove` (O(1), order not preserved) when order doesn't matter, which is the usual case in this style.

## Anti-patterns

- `Rc<RefCell<T>>` graphs where indices would do. Often a sign the data model is wrong.
- `Vec<Box<dyn Trait>>` as the default way to structure a program. Use an `enum` when the set of variants is closed and known; `dyn` when the set is open and external.
- Getters and setters around every field of a plain data struct. They add noise, not encapsulation. Reserve private fields for types with real invariants.
- Deep inheritance-style layering simulated with trait chains and wrapper structs.
- Allocating a `String`/`Vec` per item in a hot loop when a borrowed slice or reused buffer works.
- Cloning to appease the borrow checker. Restructure (indices, split borrows, `mem::take`) so the clone isn't needed.
- Premature SoA, arenas, and bit-packing in code that handles 50 items once at startup. See below.

## When not to bother

DOD is about choosing the representation that matches the workload. If the data is small, the code runs rarely, or it's glue/CLI/config code, a straightforward readable struct is correct. Don't contort cold code. The rule of thumb: *design the data model deliberately everywhere (cheap and good for clarity); apply layout optimizations (SoA, packing, arenas) only where the workload is big or hot, and say what you measured or why you expect it to matter.*

## Further reading

- Mike Acton, "Data-Oriented Design and C++", CppCon 2014 (YouTube).
- Richard Fabian, *Data-Oriented Design* (free online): dataorienteddesign.com/dodbook
- Andrew Kelley, "A Practical Guide to Applying Data-Oriented Design", Handmade Seattle 2021 (YouTube).
- Nicholas Nethercote et al., *The Rust Performance Book*: nnethercote.github.io/perf-book
- Catherine West, "Using Rust for Game Development" (RustConf 2018), the origin of the "ECS and indices instead of pointers" argument for Rust.
- Alexis Beingessner, *Learn Rust With Entirely Too Many Linked Lists* (rust-unofficial.github.io/too-many-lists): why pointer-heavy structures fight Rust and what to do instead.
