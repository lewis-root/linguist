# Rattle detection evaluation kit

> **Historical evaluation tooling.** This directory documents the earlier
> 8,828-file evaluation corpus and its historical detector results. The audited
> 7,496-case benchmark is a separate experiment with a different corpus; the two
> must not be compared as if they were the same run.

`.rt` is shared by Rattle, React Templates and raytracer scene formats, so
`languages.yml` lists it under `generic.yml` and `heuristics.yml` decides from
content. This directory holds the reusable corpus builder, classifier, reporter,
source provenance and historical metrics.

## Two benchmarks, kept separate

| Benchmark | Corpus | Result file |
|---|---|---:|
| Legacy detector evaluation | 8,828 files | `metrics.json` |
| Audited content-only benchmark | 7,496 cases | `metrics-audited.json` |

The legacy corpus is the one reproduced by `build_corpus.py` in this directory.
The audited benchmark is the frozen summary from the audit; its corpus and
runner are not in this repository. Do not use the legacy percentages as the
audited result.

## Legacy corpus

`build_corpus.py` assembles 8,828 files. Every file's origin and expected
classification are written to `corpus/manifest.tsv`; the external sources and
their commits are pinned in `sources.lock`.

| class  | meaning                                   | files |
| ------ | ----------------------------------------- | ----- |
| rattle | genuine `.rt` from the Rattle repository  | 8,005 |
| rust   | real Rust sources renamed to `.rt`        |   688 |
| react  | React Templates markup (`.rt`)            |    86 |
| minirt | raytracer scene files (`.rt`)             |    35 |
| shell  | BRL-CAD `.rt` shell scripts               |     4 |
| edge   | synthetic boundary cases (empty, prose…)  |    10 |

The genuine files are split by directory so tuning cannot see the held-out
half: `compiler/` and `tests/` form the dev split (6,114 files); `library/`,
`reference/`, `examples/`, `third_party/`, `tools/`, `build/` and `bazel/` form
the held-out split (1,891 files). Rust is split by project (ripgrep and tokio
dev; serde, clap and syn held out); React Templates and miniRT are split by
content hash.

## Reproduce the legacy corpus

```sh
# from the repository root, with Ruby 3.3 and the gems in the Gemfile
bundle install
rake compile

rattle-eval/fetch_sources.sh
RATTLE_SRC=/path/to/rattle/repo python3 rattle-eval/build_corpus.py
ruby -Ilib rattle-eval/classify.rb rattle-eval/corpus/manifest.tsv /tmp/results.tsv
python3 rattle-eval/report.py /tmp/results.tsv --split dev
python3 rattle-eval/report.py /tmp/results.tsv --split heldout
```

`RATTLE_SRC` must point at a checkout of the Rattle source tree (the 8,005
`.rt` files). `classify.rb` uses the checkout it is run from, so run it once
before and once after a heuristic change to compare. `fetch_sources.sh` clones
the source repositories but does not re-checkout the revisions recorded in
`sources.lock`; treat that as a reproducibility limitation.

## Historical results (legacy detector)

Recorded in `metrics.json`. These are results from the earlier detector, not
the audited 20-rule detector.

| measurement                     | original | legacy improved |
| ------------------------------- | -------- | --------------- |
| Rattle recall, dev              | 59.99 %  | 65.19 %         |
| Rattle recall, held-out         | 70.23 %  | 75.36 %         |
| Rattle recall, all genuine      | 62.41 %  | 67.60 %         |
| Rust false positives            | 0 / 688  | 0 / 688         |
| React Templates false positives | 0 / 86   | 0 / 86          |
| miniRT false positives          | 0 / 35   | 0 / 35          |
| BRL-CAD shell detection         | 4 / 4    | 4 / 4           |

The first held-out run of the legacy rule set reported two Rust false positives
(`clap_builder/src/builder/arg.rs` and `arg_group.rs`, where a struct field is
named `requires`). The same-line clause rule was anchored to a `fn` signature,
which removed both without losing any detection; the table records the rerun.

## Audited benchmark

The audited content-only result is recorded in `metrics-audited.json`:

| Metric | Result |
|---|---:|
| Cases | 7,496 |
| True positives | 2,500 |
| False positives | 0 |
| False negatives | 439 |
| Recall | 85.06 % |
| Precision | 100.00 % |

This is a separate frozen corpus. The scripts in this directory do not
reconstruct that 7,496-case run, and its metrics must not be mixed with the
legacy 8,828-file table above.

## Why recall stops where it does

Rattle is a Rust dialect: a Rattle file may contain no syntax that Rust lacks.
The audited 20 rules match only constructs Rust does not have — inner and outer
proof attributes (`#[total]`, `#[never_panics]`, `#[unconfined]`, `#[partial]`,
`#![dialect]`, `#![targets]`), contract clauses in braced and
signature-adjacent forms, `total_if` / `panics_only_if`, ghost/pin syntax,
named impls, the Rust ABI and derivable `Drop`.

The audited rule set does not claim parenthesised clauses, top-level
`datatype` declarations, top-level `from ... use` imports, or `prove!`.
The first three are not valid Rattle forms as written in the old fixtures;
`prove!` is valid Rattle and remains a documented known gap in
`test/fixtures/Rattle/known-gaps/`.

The legacy text above describes the historical detector's own vocabulary and
must not be read as a description of the audited 20-rule implementation.

## Known limitations

- A clause keyword inside a block comment (`/* … requires x > 0 … */`) is still
  claimed as Rattle. Linguist's heuristic rules see plain text and have no
  comment state, so this cannot be fixed in `heuristics.yml` alone.
- Heuristics only read the first 50 KB of a file
  (`Linguist::Heuristics::HEURISTICS_CONSIDER_BYTES`). A very large file whose
  only marker appears later would be missed.
- Rust sources renamed to `.rt` with no Rattle marker stay unclassified rather
  than becoming Rattle. That is the intended safe default.
- `prove!` is valid Rattle but is not recognized by the audited 20-rule
  detector. Adding it requires separate negative-case testing because ordinary
  Rust can define a macro with the same name.
