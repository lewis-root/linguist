# Rattle real-world benchmark data

This directory contains the reproducible corpus manifest, synthetic regression
cases, the aggregation script, and the latest machine-readable summaries for
`script/rattle-real-world-benchmark`.

Raw `*.cases.jsonl` files and `corpus.jsonl` are intentionally ignored: they
are large and can be rebuilt from the pinned repositories.

## Corpus

`repos.json` pins positive and negative repositories. The runner builds one
observation per unique file content SHA. The current corpus has:

| Scenario | Cases | Meaning |
|---|---:|---|
| `positive_native` | 9,519 | `.rt` files from Rattle repositories; expected Rattle |
| `rattle_disguised` | 9,519 | The same files renamed `.rs`; extension says Rust |
| `rattle_rs` | 1 | A real `.rs` Rattle sample |
| `rattle_dialect_rs` | 200 | Rattle-dialect `.rs` files sampled from v8 |
| `negative_disguised` | 31,409 | Non-Rattle `.rt` files renamed from Rust, React Templates, raytracer, etc. |
| `negative_native` | 31,409 | The same negatives with their native extensions |
| `positive_rust_native` | 3,360 | Ordinary Rust `.rs` files; must remain Rust |
| `mixed` | 250 | Small hand-built disambiguation cases |
| `synthetic` | 56 | Hand-built positive/negative syntax cases |

## Reproduce

```bash
cd /workspace/project
ruby script/rattle-real-world-benchmark --build
bundle exec ruby -Ilib script/rattle-real-world-benchmark \
  --impl-root /workspace/project \
  --out RATTLE_BENCHMARK_DATA/results/current
python3 RATTLE_BENCHMARK_DATA/analyze.py
```

Compare implementations with the same corpus:

```bash
bundle exec ruby -I/workspace/impls/previous/lib \
  script/rattle-real-world-benchmark \
  --impl-root /workspace/impls/previous \
  --out RATTLE_BENCHMARK_DATA/results/previous
bundle exec ruby -I/workspace/impls/upstream/lib \
  script/rattle-real-world-benchmark \
  --impl-root /workspace/impls/upstream \
  --out RATTLE_BENCHMARK_DATA/results/upstream
```

## Interpretation

Headline precision uses `negative_disguised`, not the native negative set:
renaming a Rust/React Templates/raytracer file to `.rt` is the actual
ambiguity. `negative_native` checks that native extensions still win.

`intentional_override` records modeline/shebang/vendor/generated/documentation
precedence. Those cases are excluded from the heuristic-adjusted view but kept
in the raw view.
