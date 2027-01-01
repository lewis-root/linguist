# Known Rattle detection gaps

`prove-macro.rt` is valid Rattle: `prove! { ... };` is documented in the Rattle
reference. The current audited 20-rule detector does not recognize it because
`prove!` is not one of its content signals. A future rule needs separate
negative-case testing and benchmark evidence before it is added.

This directory is intentionally outside the direct `*.rt` fixture glob used by
`test/test_heuristics.rb`, so the known gap is documented without being treated
as a passing positive fixture.
