# Rattle upstream watch

Last checked: 2026-12-31

## Canonical PR

- Repository: `github-linguist/linguist`
- PR: `#8421` (`Constantine3:codex/add-rattle`)
- State: open, `mergeable=true`, `mergeable_state=blocked`
- Base: `master`
- Head at last check: `ed0dbfc1f688989d1345bafb52f495e99c32172a`
- Commits: 6
- Diff: 543 additions, 0 deletions, 19 files
- Reviews: none submitted
- Review comments: none
- CI: no checks reported; `statusCheckRollup` is empty

The PR is still the canonical upstream contribution. It is not a review queue
item we can drive from this workspace; no maintainer has responded yet.

## New upstream commit

`ed0dbfc1` — "Use the Rattle Foundation grammar and Rust mode in Ace"

- Author: `Constantine3`
- Date: 2026-12-31T08:24:58Z
- Diff: 172 additions, 48 deletions, 11 files
- Source: `github-linguist/linguist#8447` (closed in favor of #8421)
- Changes:
  - `.gitmodules`: remove `rattle-editors`, add `vscode-rattle`
  - `grammars.yml`: point at `vendor/grammars/vscode-rattle`
  - `languages.yml`: update `Rattle.ace_mode` and add
    `Rattle.code_highlighting`
  - `samples/Rattle/source.rattle`: sample updates
  - `test/test_language.rb`: assert the new color/grammar/Ace values
  - vendor submodule
- Detection impact: **none**. No `heuristics.yml`, `generic.yml`, or
  `samples` detection behavior changed.

### Decision

Accept this commit when reconciling with upstream. It improves highlighting
and editor integration and correctly credits `ry8h` for the grammar work. Do
not cherry-pick it into a detection commit, and do not replace the local
heuristic block with the upstream one.

The vendor change means a reconciliation will need submodule initialization:
`git submodule update --init --recursive`. There is no detection implication.

## Earlier upstream state

`29c18d06` is the upstream commit that is tree-identical to the earlier local
work at `24de520c` / `2a80634e`. It contains the original Rattle heuristic but
not the later local fixes:

- `618268b3` — pin/ghost prose anchoring
- `0461387a` — benchmark deduplication and diagnostics
- `96466a9d`, `bbc2e61e`, `40b669de`, `dfcbff16`, `3b1cf02f` — earlier local
  heuristic hardening

Upstream `29c18d06` still has the four false positives documented in
`RATTLE_PROGRESS.md` (`requires (true);`, `ghost => {}`, `spec = value`, and
`#[link_name]`). It is a valid but weaker version.

## Duplicate/closed PRs

- `#8447` — closed; changes now folded into #8421 via `ed0dbfc1`.
- `#8428` — closed; do not revive.

## What would change the local plan

Adopt or adapt upstream only when one of these happens:

1. A maintainer review makes a concrete correctness or compatibility request.
2. A new upstream commit changes detection behavior (`heuristics.yml`,
   `generic.yml`, or `samples`).
3. The grammar submodule changes in a way that affects tests or packaging.

Do not rewrite local history or force-push. Do not open a competing PR. Do not
merge `#8421` unless explicitly asked.
