# Historical Rattle fixtures

These files are retained for provenance from the earlier Rattle implementation.
They are intentionally outside the direct `*.rt` fixture glob used by
`test/test_heuristics.rb`, so they are not active Rattle positive fixtures.

- `antt-declaration.rt` — AnTT-style declaration syntax. It is not valid
  top-level Rattle as written.
- `clause-paren.original.rt` — parenthesised clause form from the earlier
  implementation. The documented Rattle form uses braces; the active fixture
  now uses braces.
- `from-use.original.rt` — top-level import form from the earlier
  implementation. Rattle imports in `.rt` files use
  `ghost { from ... use ... };`; the active fixture now uses that form.
