# Rattle detection progress

Last updated: 2026-12-31

## Current state

- Repository: `Constantine3/linguist`
- Working branch: `rattle-rt-detection`
- Canonical upstream PR: `github-linguist/linguist#8421`
- Base for this work: `96466a9d`
- Local commits for this round:
  - `618268b3` — tighten pin and ghost detection against prose
  - `0461387a` — deduplicate the benchmark and report language overrides
  - documentation commit follows this file
- Rattle heuristic rules: 15
- Upstream head at time of writing: `ed0dbfc1` (grammar/editor-only, no
  heuristic changes)

## Benchmark

Unique files (7,643 real `.rt` files, 20 negatives):

| Metric | Value |
|---|---:|
| True positives | 5,915 |
| False negatives | 1,728 |
| False positives | 0/20 |
| Precision | 100.00% |
| Recall | 77.39% |
| Identifiable-syntax files | 5,955 |
| Identifiable-syntax recall | 99.33% |
| Content-only ceiling | 77.91% |

All entries (8,002 glob entries, symlink aliases included):

| Metric | Value |
|---|---:|
| True positives | 6,238 |
| False negatives | 1,764 |
| False positives | 0/20 |
| Recall | 77.96% |
| Identifiable-syntax recall | 99.19% |
| Content-only ceiling | 78.59% |

The unique-file view is the headline. All entries are available with
`--all-entries` for comparison with older notes.

## What changed in this round

1. **Pin fields are anchored to code contexts.** The old
   `\bpin name:` rule matched a doc comment in Antt (`pin zeroed:`). The field
   rule now requires line start, `pub`, or a struct/parameter boundary.
2. **Pin references and ghost fields are line-scoped.** `&pin mut` in comments
   or strings no longer claims a Rust file. Ghost/pin fields on a code line
   still match, including `pub pin` and inline fields.
3. **Regression coverage was expanded** for real Rattle pin fields, pin
   parameters, pin references, `pub pin`, and prose/string negatives.
4. **Benchmark methodology was corrected.** Unique files are deduplicated by
   `realpath`; the identifiable-syntax oracle uses the same anchored pin/ghost
   rules as the heuristic; non-Rattle detections are reported.

## Evidence

- `script/check-regex-compatibility --engine ruby|go|rust lib/linguist/heuristics.yml`
  passes: 472 regexes, 0 failures on each engine.
- Focused heuristic tests (`-n /rt/`): 3 runs, 46 assertions, 0 failures.
- Focused Rattle `test_blob` tests: 60 assertions, 0 failures.
- Full `rake test`: 2,141 runs, 41,912 assertions, 2 failures, 9 errors.
  All failures are pre-existing environment/fixture failures in
  `test_language` (missing `vendor/CodeMirror` files) and `test_repository`
  (Rugged missing test commit objects). They are unrelated to Rattle.
- Antt ordinary Rust, forced to `.rt`: 0/1,618 Rattle false positives.
- Clean Rattle Rust, forced to `.rt`: 0/1,895 Rattle false positives.
- Actual `.rs` dialect fixtures: all return Rust, not Rattle.
- Regex performance on pathological 50k-line/100k-line inputs: no
  catastrophic backtracking; slowest observed case 0.18s for the contract
  rule.

Detailed before/after tables are in `RATTLE_BENCHMARK_HISTORY.md`. Accepted
and rejected signals are in `RATTLE_DECISIONS.md`.

## Remaining false negatives

- 1,688 unique files have no Rattle-specific code syntax; they are plain
  Rust-dialect source, or mention Rattle only in prose/strings. Classifying
  them would require guessing from generic Rust syntax or comments.
- 29 marked files use project-specific attributes that are deliberately not
  used: `rust_path`, `rust_name`, `intrinsic`, `system_call`, `dyn_form`,
  `ref_form`, `str_form`, `slice_form`, `tail_form`, `tail_ref_form`,
  `sized_form`, `form_in`, `keyed_by`, `uses`, `never_zero`, `derived`,
  `long_tuples`, `macro_derive`.
- 11 marked files contain LLVM `-*- C++ -*-` modelines. Linguist correctly
  returns C++ because modeline precedence is intentional.
- Four `.rs` dialect test files intentionally contain Rattle syntax. With their
  real `.rs` names they are correctly Rust.

The 90% recall target cannot be reached by content alone: the measured
content-only ceiling is 77.91% unique (78.59% all-entry). Reaching 90% would
require classifying about 924 (unique) or 913 (all-entry) files with no
Rattle-specific syntax. `.gitattributes` with
`*.rt linguist-language=Rattle` is the correct fix for such repositories.

## Remaining false positives

- None in the 20 regression fixtures.
- None in 1,618 Antt Rust files or 1,895 clean Rattle Rust files forced to
  `.rt`.
- The only non-Rattle detections in the positive corpus are 12 unique `.rt`
  files with C++ modelines. That is correct modeline precedence, not a
  heuristic false positive.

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
bundle exec ruby script/rattle-benchmark --rattle-dir /workspace/rattle
bundle exec ruby script/rattle-benchmark --rattle-dir /workspace/rattle --all-entries
bundle exec ruby -Itest test/test_heuristics.rb -n test_rt_by_heuristics
bundle exec ruby -Itest test/test_blob.rb -n '/rattle/'
for engine in ruby go rust; do
  bundle exec ruby script/check-regex-compatibility --engine "$engine" lib/linguist/heuristics.yml
done
```
