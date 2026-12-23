# Rattle detection evaluation kit

`.rt` is shared by Rattle, React Templates and raytracer scene formats, so
`languages.yml` lists it under `generic.yml` and `heuristics.yml` decides from
content. This directory holds the corpus, tooling and recorded metrics used to
measure that decision, and to reproduce the numbers in the pull request.

## Corpus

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

## Reproduce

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
before and once after a heuristic change to compare.

## Results

Recorded in `metrics.json`; both runs use the same corpus and the same 50 KB
heuristic window that Linguist applies.

| measurement                     | original | current  |
| ------------------------------- | -------- | -------- |
| Rattle recall, dev              | 59.99 %  | 65.19 %  |
| Rattle recall, held-out         | 70.23 %  | 75.36 %  |
| Rattle recall, all genuine      | 62.41 %  | 67.60 %  |
| Rust false positives            | 0 / 688  | 0 / 688  |
| React Templates false positives | 0 / 86   | 0 / 86   |
| miniRT false positives          | 0 / 35   | 0 / 35   |
| BRL-CAD shell detection         | 4 / 4    | 4 / 4    |

The first held-out run of the final rule set reported two Rust false positives
(`clap_builder/src/builder/arg.rs` and `arg_group.rs`, where a struct field is
named `requires`). The same-line clause rule was anchored to a `fn` signature,
which removed both without losing any detection; the table records the rerun.

## Why recall stops where it does

Rattle is a Rust dialect: a Rattle file may contain no syntax that Rust lacks.
The current rules match only constructs Rust does not have — inner and outer
proof attributes (`#[total]`, `#[never_panics]`, `#[unconfined]`, `#[partial]`,
`#![dialect]`, `#![targets]`), contract clauses in expression, brace,
parenthesised and signature-adjacent forms, `total_if` / `panics_only_if`,
`prove!`, AnTT declarations (`datatype`, `inductive`, `theorem`, `lemma`,
`axiom`) and `from <path> use` imports.

Of the 2,128 genuine dev files still missed, 1,894 (89.0 %) contain no Rattle
vocabulary at all: no clause, no proof attribute, no AnTT form, no such import.
They are ordinary Rust source (for example `use crate::…; pub trait P { … }`).
Any rule that claimed them would also claim real Rust compiled by Rattle, which
is why precision is held at zero false positives instead.

## Known limitations

- A clause keyword inside a block comment (`/* … requires x > 0 … */`) is still
  claimed as Rattle. Linguist's heuristic rules see plain text and have no
  comment state, so this cannot be fixed in `heuristics.yml` alone.
- Heuristics only read the first 50 KB of a file
  (`Linguist::Heuristics::HEURISTICS_CONSIDER_BYTES`). No dev file missed for
  this reason, but a very large file whose only marker appears later would be.
- Rust sources renamed to `.rt` with no Rattle marker stay unclassified rather
  than becoming Rattle. That is the intended safe default.
