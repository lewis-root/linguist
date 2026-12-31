# Rattle detection decisions

This file records why the heuristic looks the way it does. It is deliberately
about evidence, not about maximizing a benchmark number.

## Accepted

### Content-only Rattle signals

The heuristic claims a `.rt` file only when it sees syntax that is either
Rattle-only or structurally inconsistent with the other `.rt` languages.

Accepted signals include:

- `#[derive(... Drop ...)]` and `#[derive_where(... Drop ...)]`;
- outer `#[total]`, `#[never_panics]`, `#[partial]`, `#[unconfined]`;
- inner `#![total]`, `#![never_panics]`, `#![targets(...)]`,
  `#![dialect(...)]`;
- function contracts with braced bodies, including `requires`, `ensures`,
  `always`, `total_if`, `panics_only_if`, `canceled`, and `spec`;
- contracts on `safe fn` ABI declarations, such as
  `pub safe fn read(...) -> usize ensures { ... }`;
- named, starred (`requires*`/`ensures*`) and `io` clauses;
- `fn main() -> u8`, `impl ... as Name`, `extern "Rattle"`, `asm fn`;
- `pin` fields, parameters and pinned type positions (`pin T`, `pin self`),
  `elim`, `logic`;
- `#[thread_local(uses(...))]` and `#[unsafe(defines(...))]`;
- ghost fields and ghost clauses.

Each was checked against real files in `anthropics/rattle` and against negative
fixtures. Counts and evidence are in `RATTLE_PROGRESS.md`.

### Context-gated contracts

`requires (true);` is ordinary Rust. A clause rule that only looks for a
keyword at the start of a line is not enough: Rust function calls, struct
literals, match arms and field initializers can all put those words at the
start of a line.

The accepted contract rule requires a function signature, a line break, the
clause, and the clause's opening brace. This rejects Rust calls and struct
literals while retaining real Rattle clauses. It is the reason the local
implementation has zero false positives on the expanded negative set where the
upstream rule has four.

### Pin and ghost line scoping

Pin and ghost fields are real Rattle signals, but a comment or a Rust string can
contain the same text. The accepted patterns keep the field on a code line and
exclude comment/string delimiters before it:

```yaml
^[ \t]*(?:[^/"\x27\n]*?[,{][ \t]*)?ghost ...
^[ \t]*(?:[^/"\x27\n]*?[,{(][ \t]*)?(?:pub[ \t]+)?pin ...
```

This removed two comment-based false positives and the Antt doc-comment false
positive. It lost 11 true positives whose only signal was prose or a string:
nine `&pin mut` comments/strings and two ghost/pin test strings. That trade is
accepted because comments and strings are not code-level syntax.

### `&pin mut` is not a Rattle signal

`&pin mut self` is Rust pin-ergonomics syntax, not Rattle syntax. An earlier
draft matched it and produced 22 false positives across rust-analyzer, Bevy and
the Rust UI test suite. The rule is removed. Rattle's own pin syntax is the
field form (`pin field: T`) and the pinned type position (`pin T`, `pin self`,
`Pinned(pin u8)`); those remain accepted.

### Proc-macro derives named Drop

`#[derive(Drop)]` is Rattle's intrinsic derivable `Drop`. A Rust proc-macro
crate can export a derive with the same name. The rule therefore rejects files
that explicitly import `Drop` with `use ...::Drop;`; no file in
`anthropics/rattle` does that. This removes the one remaining real-world false
positive in the negative corpus while preserving all Rattle `Drop` derives.

### Benchmark deduplication

The benchmark now deduplicates by `File.realpath` by default. The `--all-entries`
flag preserves the old 8,002-entry view for comparison. Symlink aliases inflate
recall by about 0.56 pp and must not be used for headline numbers.

### Modeline precedence

Twelve unique Rattle `.rt` files contain an LLVM `-*- C++ -*-` modeline. Linguist
returns C++ for them by design. Modeline and shebang precedence are preserved;
the heuristic does not override them. The benchmark reports these as non-Rattle
detections rather than hiding them.

## Rejected

### Project-specific attributes as a recall shortcut

`rust_path`, `rust_name`, `intrinsic`, `system_call`, `dyn_form`, `ref_form`,
`str_form`, `slice_form`, `tail_form`, `tail_ref_form`, `sized_form`,
`form_in`, `keyed_by`, `uses`, `never_zero`, `derived`, `long_tuples` and
`macro_derive` would recover 29 of the 40 remaining marked misses.

They are rejected for now because
`test/fixtures/Generic/rt/nil/rust-custom-attributes.rt` is a valid ordinary
Rust file that uses those names as custom attributes. Without a parser-level
guarantee or a real-world negative corpus, adding them would weaken the
precision story. They need more evidence, not a broader regex.

### Any `#[derive_where(...)]`

`#[derive_where(Clone)]` is already in the negative fixture. Only a `Drop`
inside the derive is accepted, because `Drop` is not derivable in ordinary Rust.

### `#[link_name]`, `#[thread_local]`, `#[lang]`, `#[global_allocator]`, `#[repr]`, `#[inline]`

These are Rust attributes. Matching them would misclassify ordinary Rust.
`#[thread_local(uses(...))]` is different because of the Rattle-specific
`uses(...)` argument, and that form remains accepted.

### Broad keyword matching

The heuristic does not use bare `requires`, `ensures`, `ghost`, `spec`, `pin`,
`elim`, `requires` in prose, or any `#[...]` attribute as a Rattle signal.
Comments and strings are not evidence on their own.

### Unbraced contracts

The Rattle parser calls `braced_antt()` for every clause. The upstream test's
`requires lo <= hi` form is not valid Rattle syntax and must not drive the
heuristic or the test. The accepted tests use braces.

### `#![unconfined]` and outer `#[dialect(...)]`

The corpus contains one of each, but both are error fixtures: the parser rejects
`#![unconfined]` as misplaced, and the only outer `#[dialect(Rust)]` is in an
error test. They are not valid positive signals.

### `for "..."` clauses

The parser accepts `for "target" { ... }`, and real Rattle files use it. All 18
current occurrences are already detected by `asm fn`, `#[total]` or other
signals, so adding the rule would not improve the measured corpus. It is kept
as a candidate for future files, but not added without evidence that it changes
detection.

## Benchmark interpretation

- Do not report 90% recall from a few fixtures.
- Do not treat 100% precision on 19 or 20 negatives as statistical proof of
  99% precision. A 95% Wilson lower bound for 0/20 is about 83.2%; roughly 381
  clean negatives are needed for a 99% lower bound.
- Report unique-file numbers as the headline; `--all-entries` is diagnostic.
- The content-only ceiling is a real limit. `.gitattributes` with
  `*.rt linguist-language=Rattle` is the correct solution for repositories
  whose files contain no Rattle-specific syntax.

## Upstream decisions

- Keep `github-linguist/linguist#8421` canonical.
- Do not revive the closed duplicate PRs #8447 or #8428.
- Do not open a competing upstream PR.
- Upstream `29c18d06` is a valid but smaller fix. Do not replace the local
  heuristic block with it.
- Upstream `ed0dbfc1` switches the grammar vendor, Rattle color and Ace mode. It
  is a highlighting/editor change, not a detection change. It should be
  incorporated when reconciling with upstream, but it does not alter this
  heuristic work.
