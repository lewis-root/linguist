# Rattle benchmark history

## Expanded multi-project benchmark — 2026-12-31

This run uses 85,723 content-deduplicated cases and calls
`Linguist::Blob#language` for every case. It supersedes the single-repository
numbers below for headline claims.

| Scenario | Cases | Correct | TP | FP | TN | FN |
|---|---:|---:|---:|---:|---:|---:|
| `positive_native` | 9,519 | 7,186 | 7,186 | 0 | 0 | 2,333 |
| `negative_disguised` | 31,409 | 31,409 | 0 | 0 | 31,409 | 0 |
| `negative_native` | 31,409 | 31,409 | 0 | 0 | 31,409 | 0 |
| `positive_rust_native` | 3,360 | 3,360 | 0 | 0 | 3,360 | 0 |
| `synthetic` | 56 | 56 | 30 | 0 | 26 | 0 |
| `mixed` | 250 | 242 | 92 | 0 | 150 | 8 |

Headline: **7,186 / 9,519 recall = 75.49%**, **0 false positives in 31,409
disguised negatives**, precision **100.00%**. Excluding 12 modeline overrides,
recall is 7,186 / 9,507 = 75.59%.

Before/after against the same corpus:

| Implementation | TP | FP | Recall | Precision |
|---|---:|---:|---:|---:|
| Previous | 7,198 | 121 | 75.62% | 98.35% |
| Current | 7,186 | 0 | 75.49% | 100.00% |
| Upstream | 6,621 | 1 | 69.56% | 99.99% |

The 121 false positives fixed were 97 named-impl matches on qualified types,
22 `&pin mut` Rust pin-ergonomics matches, one loose pin-field match, and one
proc-macro `Drop` derive. The 12 true-positive loss is the intentional removal
of `&pin mut` comments and strings; pinned type positions recovered two files.

The content-only ceiling is 7,223 / 9,519 = 75.88%. The 90% target is therefore
unreachable without classifying 1,344 files that have no Rattle-specific
syntax.

## Earlier single-repository benchmark

All measurements use `Linguist::Blob#language` and the same positive corpus:
`anthropics/rattle` at `3237c1496`, globbed as `**/*.rt`.

Unless marked otherwise, results use **unique real files** (deduplicated by
`File.realpath`). The raw glob has 8,002 entries and 359 symlink aliases; those
aliases are reported separately with `--all-entries`.

## Corpus

| Item | Count |
|---|---:|
| Globbed `.rt` entries | 8,002 |
| Unique real files | 7,643 |
| Symlink aliases | 359 |
| Regression negatives (baseline) | 19 |
| Regression negatives (current) | 20 |
| Ordinary Rust negatives (`antt/**/*.rs` forced to `.rt`) | 1,618 |
| Clean Rattle Rust negatives (`rattle/**/*.rs`, dialect fixes excluded) | 1,895 |

The two dialect-test trees (`rattle/tests/dialect/` and
`rattle/tests/errors/dialect/`) are excluded from the clean Rust set because
they intentionally contain Rattle syntax. Their actual `.rs` filenames are
still detected as Rust by the extension strategy.

## Baseline — `96466a9d`

### Unique files, 7,643

| Metric | Value |
|---|---:|
| True positives | 5,926 |
| False negatives | 1,717 |
| False positives | 0/19 |
| Precision | 100.00% |
| Recall | 77.53% |
| Identifiable-syntax files | 5,966 |
| Identifiable-syntax recall | 99.33% |
| Content-only ceiling | 78.06% |

### All entries, 8,002

| Metric | Value |
|---|---:|
| True positives | 6,249 |
| False negatives | 1,753 |
| False positives | 0/19 |
| Recall | 78.09% |
| Identifiable-syntax recall | 99.19% |
| Content-only ceiling | 78.73% |

Supplemental ordinary Rust test: **1 false positive in 1,618** — a doc comment
containing `pin zeroed:` in `antt/crates/antt/tests/report.rs`.

## Intermediate — pin-field anchor only

| Metric | Value |
|---|---:|
| Unique true positives | 5,926 |
| Unique recall | 77.53% |
| False positives | 0/20 |
| Ordinary Rust false positives | 0/1,618 |

This confirmed that anchoring the field pattern preserved every real pin-field
match. The later `&pin mut` and ghost/pin prose fixes changed the result.

## Current — `618268b3` / `0461387a`

### Unique files, 7,643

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

### All entries, 8,002

| Metric | Value |
|---|---:|
| True positives | 6,238 |
| False negatives | 1,764 |
| False positives | 0/20 |
| Recall | 77.96% |
| Identifiable-syntax recall | 99.19% |
| Content-only ceiling | 78.59% |

### Negative tests

| Corpus | Rattle false positives |
|---|---:|
| Regression fixtures | 0/20 |
| `antt/**/*.rs` forced to `.rt` | 0/1,618 |
| Clean `rattle/**/*.rs` forced to `.rt` | 0/1,895 |
| All `rattle/**/*.rs` forced to `.rt` | 4/2,057 intentional dialect fixtures |

The four exceptions are Rattle dialect test files that deliberately contain
Rattle syntax while carrying a `.rs` extension. They are not ordinary Rust,
and with their real `.rs` names Linguist correctly returns Rust.

### Delta from baseline

| Metric | Baseline | Current | Delta |
|---|---:|---:|---:|
| Unique TP | 5,926 | 5,915 | −11 |
| Unique recall | 77.53% | 77.39% | −0.14 pp |
| All-entry TP | 6,249 | 6,238 | −11 |
| All-entry recall | 78.09% | 77.96% | −0.13 pp |
| Regression FP | 0/19 | 0/20 | unchanged |
| Antt FP | 1/1,618 | 0/1,618 | −1 |

The 11 lost true positives are:

- 9 files whose only signal was `&pin mut` in a comment or string;
- 2 files whose only signal was `ghost`/`pin` syntax inside Rust string literals.

Those files are genuine Rattle, but classifying them from comments or strings
is not defensible. The trade removes two comment-based false positives and the
Antt doc-comment false positive without adding any code-level false positive.
No file containing real `&pin mut` code or real ghost/pin fields was lost.

The identifiable-syntax ceiling changed from 78.06% to 77.91% because the
benchmark oracle was corrected at the same time to use the anchored pin/ghost
patterns. This is a methodology correction, not a heuristic regression.

The remaining 40 marked misses are:

- 29 files whose only marker is a project-specific attribute
  (`rust_path`, `intrinsic`, `keyed_by`, `dyn_form`, etc.). These attributes
  are deliberately not used because ordinary Rust can define attributes with
  the same names. See `RATTLE_DECISIONS.md`.
- 11 files with an LLVM `-*- C++ -*-` modeline. Linguist correctly returns C++
  because modeline precedence is intentional.

So the heuristic finds 5,915 of the 5,944 marked files that are not overridden
by a modeline: **99.51%**. The 99.33% figure above counts the 11 modeline
overrides as misses.

## Reproduction

```bash
cd /workspace/project
bundle exec ruby script/rattle-benchmark --rattle-dir /workspace/rattle
bundle exec ruby script/rattle-benchmark --rattle-dir /workspace/rattle --all-entries
bundle exec ruby /tmp/antt_neg.rb
bundle exec ruby /tmp/rust_neg_clean.rb
```

`/tmp/antt_neg.rb` and `/tmp/rust_neg_clean.rb` are small harnesses that rename
each `.rs` file to `x.rt` before calling `Blob#language`; they are not part of
the repository.

## Interpretation

The 90% recall target remains unreachable by content alone. Even if every file
with identifiable Rattle syntax were detected, recall would be 77.91% unique
(5,955/7,643) and 78.59% all-entry (6,289/8,002). Reaching 90% would require
classifying roughly 924–913 files that have no Rattle-specific syntax, i.e.
more than half of the 1,688–1,713 plain Rust-dialect files. That cannot be done
without sacrificing precision.
