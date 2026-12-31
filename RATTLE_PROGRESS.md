# Rattle detection progress

Last updated: 2026-12-31

## Current state

- Repository: `Constantine3/linguist`
- Working branch: `rattle-rt-detection`
- Canonical upstream PR: `github-linguist/linguist#8421`
- Base for this work: `96466a9d`
- Local benchmark/regression commit: `a279a9ce`
- Rattle heuristic rules: 15
- Upstream head at time of writing: `ed0dbfc1` (grammar/editor-only, no
  heuristic changes)

## Expanded real-world benchmark (2026-12-31)

The benchmark now uses 85,723 content-deduplicated cases from multiple pinned
repositories and calls `Linguist::Blob#language` for every case. The headline
positive set is 9,519 Rattle `.rt` files; the headline negative set is 31,409
non-Rattle files renamed to `.rt` (Rust, React Templates, raytracer scenes and
other formats). See `RATTLE_BENCHMARK_DATA/README.md`.

| Metric | Previous | Current | Upstream |
|---|---:|---:|---:|
| True positives | 7,198 | 7,186 | 6,621 |
| False negatives | 2,321 | 2,333 | 2,898 |
| False positives | 121 | 0 | 1 |
| Recall | 75.62% | 75.49% | 69.56% |
| Precision | 98.35% | 100.00% | 99.99% |
| Specificity | 99.61% | 100.00% | 100.00% |

After excluding the 12 intentional modeline overrides, the current raw and
heuristic-adjusted positive counts are 7,186/9,519 (75.49%) and 7,186/9,507
(75.59%). The synthetic suite is 56/56 correct (30 positive, 26 negative), and
all 3,360 ordinary Rust `.rs` files remain Rust.

## Independent validation (2026-12-31)

A second content-only benchmark uses 13 Rattle projects and 12 non-Rattle
projects not present in `RATTLE_BENCHMARK_DATA`. It has 2,839 unique positive
`.rt` files, 4,457 ambiguous negatives, and 14,927 total negatives; every label
comes from `Linguist::Blob#language`. See `RATTLE_INDEPENDENT_DATA/README.md`.

| Metric | Current |
|---|---:|
| Positive TP / FN | 2,417 / 422 |
| File-weighted recall | 85.14% |
| Ambiguous-negative FP / TN | 0 / 4,457 |
| Precision | 100.00% |
| Validation recall | 92.28% (490 / 531) |
| Held-out recall | 83.49% (1,927 / 2,308) |
| Project-macro recall | 93.65% |

The independent corpus again shows a content ceiling: 421 of 422 false
negatives have no Rattle-specific marker in the first 50 KiB, and one has
`#[total]` only after that window. All 2,417 marker-bearing positives are
detected. The project-macro figure is above 90%, but file-weighted recall is
not; the two large outliers are `midagedev-battle` (370 / 545) and
`kixel-ai-snek` (1,188 / 1,394). Eleven of the 13 projects are at or above
90%; the other two are mostly unmarked Rust-dialect Rattle code.

The independent benchmark also covers the Rattle ABI form
`pub safe fn ... ensures { ... }`, which the earlier function-signature prefix
missed. Adding `safe` to that prefix recovered two validation files and no
negative files (2,415 to 2,417 true positives, zero false positives).


all 3,360 ordinary Rust `.rs` files remain Rust.

The 90% target is not reachable from content alone on this corpus. Only 7,223
of the 9,519 positives (75.88%) contain any Rattle-specific marker at all; the
remaining 2,296 are plain Rust-dialect files, comments, or strings. The
identifiable-syntax recall is 99.48% (7,186/7,223), and the remaining misses
are project-specific attributes, late files, and modeline overrides.

### Earlier 7,643-file benchmark

The earlier, single-repository benchmark (7,643 unique real files) measured
5,915 true positives, 1,728 false negatives, 0/20 false positives, 77.39%
recall, and a 77.91% content-only ceiling. Its detailed history is retained in
`RATTLE_BENCHMARK_HISTORY.md`; the expanded benchmark above supersedes it for
headline claims.

## What changed in this round

1. **The P1 regex was made RE2-safe.** The negative lookahead in the old
   contract rule was removed. All 473 patterns pass Go, Ruby and Rust regex
   compatibility checks.
2. **Ordinary Rust calls are not contracts.** `requires (true);` is a Rust
   call, not a Rattle clause. The accepted rule requires a function signature,
   a line break, the clause keyword and an opening brace.
3. **`&pin mut` was removed.** It is Rust pin-ergonomics syntax and caused 22
   real-world false positives. Rattle's own pinned type position (`pin T`,
   `pin self`, `Pinned(pin u8)`) was added instead.
4. **Named impls were narrowed.** The rule now requires the name to be
   immediately before the body brace, so qualified types such as
   `<T as Trait>::Assoc` do not match.
5. **Proc-macro `Drop` derives are excluded.** A file importing `Drop` with
   `use ...::Drop;` is ordinary Rust; Rattle derives `Drop` intrinsically.
6. **The benchmark was rebuilt.** It now covers multiple projects, React
   Templates, raytracer scenes, ordinary Rust renamed to `.rt`, real Rattle
   standard/core/compiler/example/test files, and 56 synthetic cases.
7. **Regression coverage was expanded** for contract forms, ghost/pin fields,
   pinned types, inner/outer attributes, derive `Drop`, named impls, exit
   status, Rust ABI, and the ordinary-Rust negative cases.

## Evidence

- `script/check-regex-compatibility --engine ruby|go|rust lib/linguist/heuristics.yml`
  passes: 473 regexes, 0 failures on each engine.
- `test/test_heuristics.rb`: 187 runs, 3,207 assertions, 0 failures.
- `test/test_blob.rb`: 27 runs, 11,090 assertions, 0 failures.
- Focused heuristic tests (`-n /rt/`): 3 runs, 46 assertions, 0 failures.
- Focused Rattle `test_blob` tests: 1 run, 65 assertions, 0 failures.
- Precedence check: 9/9 cases pass (plain/native Rattle, force-Rust,
  `.rs` Rattle, generated/vendored/documentation/undetectable nil, ordinary
  Rust).
- Expanded benchmark: 31,409/31,409 disguised negatives correct, 3,360/3,360
  ordinary Rust `.rs` files correct, 56/56 synthetic cases correct.
- Full `rake test`: 2,141 runs, 41,917 assertions, 2 failures, 9 errors. All
  are pre-existing environment failures: `test_language` needs the absent
  `vendor/CodeMirror` checkout, and `TestRuggedRepository` needs missing test
  commit objects. No Rattle test fails.

Detailed before/after tables are in `RATTLE_BENCHMARK_HISTORY.md`. Accepted
and rejected signals are in `RATTLE_DECISIONS.md`.

## Remaining false negatives

The expanded benchmark has 2,333 raw false negatives (2,321 after excluding
12 intentional modeline overrides):

- 2,276 have no Rattle-specific code marker at all; they are plain
  Rust-dialect source, comments, or strings. Classifying them would require
  guessing from generic Rust syntax.
- 30 have only project-specific attributes that are deliberately not used:
  `rust_path`, `rust_name`, `intrinsic`, `system_call`, `dyn_form`, `ref_form`,
  `str_form`, `slice_form`, `tail_form`, `tail_ref_form`, `sized_form`,
  `form_in`, `keyed_by`, `uses`, `never_zero`, `derived`, `long_tuples`,
  `macro_derive`.
- 15 have a marker that the current rules do not match, mainly files larger
  than the 50,000-byte heuristic cap and nested-module `fn main() -> u8`.
- 12 are modeline overrides: Linguist correctly returns C++ for an LLVM
  `-*- C++ -*-` modeline. This is precedence, not a heuristic miss.

The 90% recall target cannot be reached by content alone: only 7,223 of 9,519
positive files (75.88%) contain any Rattle-specific marker, and the measured
identifiable-syntax recall is 99.48%. Reaching 90% would require classifying
about 1,344 files with no Rattle-specific syntax. `.gitattributes` with
`*.rt linguist-language=Rattle` is the correct fix for such repositories.

## Remaining false positives

- None in 31,409 disguised negatives, 31,409 native negatives, 3,360 ordinary
  Rust `.rs` files, or 56 synthetic cases.
- The only non-Rattle detections in the positive corpus are 12 `.rt` files
  with C++ modelines. That is correct modeline precedence, not a heuristic
  false positive.

## Next

The next useful engineering work is not another broad regex. It is:

1. Expand the ordinary-Rust negative corpus beyond Rattle's own tree and keep
   the zero-false-positive result.
2. Consider the parser-backed `for "target" { ... }` clause only if a future
   corpus shows it changes detection; all 18 current occurrences are already
   detected by other signals.
3. Re-check the project-specific attributes only with a parser-level
   guarantee or a much larger negative corpus.
4. Reconcile with upstream `ed0dbfc1` (grammar/editor) without replacing the
   stronger heuristic block.
5. Continue watching `#8421` for new review findings; do not let upstream
   activity dictate the local heuristic direction.

## Reproduce

```bash
cd /workspace/project
ruby script/rattle-real-world-benchmark --build
bundle exec ruby -Ilib script/rattle-real-world-benchmark \
  --impl-root /workspace/project \
  --out RATTLE_BENCHMARK_DATA/results/current
python3 RATTLE_BENCHMARK_DATA/analyze.py
bundle exec ruby -Itest test/test_heuristics.rb -n /rt/
bundle exec ruby -Itest test/test_blob.rb -n '/rattle/'
for engine in ruby go rust; do
  script/check-regex-compatibility --engine "$engine" lib/linguist/heuristics.yml
done
bundle exec ruby script/rattle-precedence-check --impl-root /workspace/project
```
