# Independent Rattle detection benchmark

This corpus is deliberately separate from `RATTLE_BENCHMARK_DATA`. It contains
13 Rattle projects and 12 non-Rattle projects that were not used to design the
baseline heuristic. The runner labels every case with
`Linguist::Blob#language`; `analyze.py` only aggregates those labels.

The corpus contains 20,855 content-deduplicated observations. The headline
sets used below are:

| Set | Cases | Meaning |
|---|---:|---|
| positive `positive_native` | 2,839 | `.rt` files from the independent Rattle repositories |
| ambiguous negative | 4,457 | 155 natural non-Rattle `.rt` files and 4,302 project `.rs` files renamed to `.rt` |
| all negative | 14,927 | ambiguous negatives plus native `.rs` files from both manifests |
| held-out positive | 2,308 | projects measured only after the heuristic was frozen |
| validation positive | 531 | projects inspected while fixing the implementation |

## Reproduce

The repositories are pinned in `repos.json`; their checkouts live outside this
repository at `/workspace/independent/repos`.

```bash
cd /workspace/project
bundle exec ruby -Ilib script/rattle-real-world-benchmark \
  --build \
  --manifest RATTLE_INDEPENDENT_DATA/repos.json \
  --data-root RATTLE_INDEPENDENT_DATA

bundle exec ruby -Ilib script/rattle-real-world-benchmark \
  --impl-root /workspace/project \
  --manifest RATTLE_INDEPENDENT_DATA/repos.json \
  --data-root RATTLE_INDEPENDENT_DATA \
  --out RATTLE_INDEPENDENT_DATA/results/current

python3 RATTLE_INDEPENDENT_DATA/analyze.py
```

`corpus.jsonl`, per-case JSONL, and full false-negative snippets are ignored;
the summaries, aggregate JSON, and project CSV are retained.

## Results

Current implementation, 2,839 independent positive `.rt` files:

- TP 2,417, FN 422, recall 85.14% (95% Wilson CI 83.78-86.40%).
- FP 0, TN 4,457 on ambiguous negatives; precision 100% (95% Wilson CI
  99.84-100%).
- All 14,927 negatives stayed non-Rattle.
- Per-project macro recall 93.65%; file-weighted recall is dominated by two
  large, mostly contract-free projects.
- Held-out split: 1,927 / 2,308 = 83.49%.
- Validation split: 490 / 531 = 92.28%.

The `safe fn` contract change was measured separately:

| Implementation | TP / 2,839 | Recall |
|---|---:|---:|
| without the `safe` modifier | 2,415 | 85.07% |
| with the `safe` modifier | 2,417 | 85.14% |

The two recovered files are
`jsl-cascabel/gpu/cuda/src/ffi.rt` and `jsl-cascabel/vision/fcos/src/ffi.rt`.
Both use `pub safe fn ... ensures { ... }`, which the old function-signature
prefix excluded.

## Why 90% is not reached

Of the 422 false negatives:

- 421 have no Rattle-specific token in the first 50 KiB that Linguist examines;
- 1 has `#[total]` only after the 50 KiB heuristic window
  (`jsl-cascabel/civil/tz/src/data.rt`).

All 2,417 marker-bearing positive files are detected. The 422 unmarked files
are ordinary Rust-dialect Rattle programs with no contract, attribute, ghost,
pin, named impl, `main -> u8`, or other content-level discriminator. Claiming
them from content would require treating ordinary Rust syntax as Rattle and
would put the negative set at risk. The residual is therefore a lexical
ceiling, not a missing regex for a known Rattle-only construct.

The training script's `Linguist::Blob#language` path is content-only. This
repository has no Go inference or repository-neighbor classifier; the only Go
component is the regex compatibility checker. A production classifier with
repository context may do better, but that behavior cannot be reproduced or
validated here.

## Files

- `repos.json` - pinned repositories, ground truth, split, and metadata.
- `corpus_meta.json` - checkout verification and per-project counts.
- `analyze.py` - metrics, Wilson intervals, project-cluster bootstrap,
  false-negative categories, and collision audit.
- `results/aggregate.json` - machine-readable comparison of current, previous,
  and upstream implementations.
- `results/projects.csv` - per-project recall/specificity.
- `results/false_positives.json` - current implementation's false positives
  (empty).
