# qMemory public demo dataset

`qmemory-demo.sql` is a self-contained SQLite dump used by `qmemory demo`.

It is a **sanitized subset** of a personal research memory:

- 74 general investment-research and method notes (`E/P/M/F` prefixes) with
  their titles, claims, triggers, entities, falsifiers and edges;
- 15 qMemory platform/template notes from the project ledger;
- all research-note bodies are cleared, and the original source database is
  not included;
- no actual positions, account data, private URLs, personal names, or
  internal prompts are included.

The dump contains no `sources`, `evidence`, or `outcomes` rows.  It is a
knowledge-graph demo, not a claims-of-performance dataset.

Load it with:

```bash
qmemory demo                 # loads into ~/.qmemory/demo/demo.db and opens the console
qmemory demo --prepare-only  # just prepare the SQLite database
```
