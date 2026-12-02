# WSL static SQLite schema projection — issue #7

Deterministic offline projection of SQLite schema evidence embedded in the
package-owned app build. It is a follow-up to the accepted WSL semantic
projection and does not open or inspect the user's actual SQLite database.

## Scope and method

Input is limited to JavaScript files under .vite/build/ inside the installed
app.asar, read through the tested ASAR integrity reader from
experiments/wsl-semantic/semantic.py.

The extractor accepts CREATE TABLE only when Python sqlite3 parses the complete
static statement and reports its columns. It discovers the minified helper
whose returned operation kind is addColumnIfMissing, then accepts only literal
table/column/definition calls. It records exact migration identifiers and
static index-to-table relations, rejects dynamic template statements rather
than guessing, and stores derived identifiers and column metadata rather than
raw application source.

It writes five DuckDB/Parquet tables, compares every table both ways with
EXCEPT ALL, reopens the database read-only, checks its own source hash and
writes manifest.json last.

Static package schema is candidate evidence. It does not prove which migrations
ran, that the installed user's database has this exact schema, or that a table
belongs to ordinary Chat history.

## Reproduce

From experiments/wsl-schema, with the accepted hash-pinned DuckDB environment:

    PYTHONPATH=../wsl-semantic python -m unittest -v test_schema_static
    PYTHONPATH=../wsl-semantic python schema_static.py schema-a
    PYTHONPATH=../wsl-semantic python schema_static.py schema-b
    cmp schema-a/manifest.json schema-b/manifest.json

Generated DuckDB/Parquet snapshots stay local and are ignored by Git.

## Accepted WSL observation: package 26.1123.92249

Extractor SHA256:
bf1bca84ea14e30a9812bb8f87424d1abd19e7c4aa548d8c4084491398d98bbe

Test SHA256:
c2e8c13a94fed5604592ff30c21b77c03b9283b53d5f1a4955b0c898124f8475

Six fixture tests PASS. Two independent real-package runs produced
byte-identical manifests and Parquet parity PASS.

| table | rows | logical SHA256 |
| --- | ---: | --- |
| migrations | 14 | 7ffa00c8ac5ce481117c48c85122fd271a082b45e430e60fbe334c9fe671d85c |
| add_columns | 129 | ff8af2d384f84ff425305208587cb69888989e0e996af86625a81b73795ad07a |
| schema_tables | 40 | 036e36342d08b9cecba072be86dc5098640fd80eba0d3b19285828f2a6027dfe |
| schema_columns | 253 | d18a1ba8d35214be15f0e96765bb67522a0344fd00aae2bf63ab040ef5fc0146 |
| schema_indexes | 28 | 22da416444631e2d56caf59c8ff919e014e334a716f9257d757ccd6eabf2184e |

Within this bounded static surface, local_thread_catalog has an early
12-column CREATE TABLE definition and a later 17-column replacement form.
Literal add-column operations also identify thread_source, source_recency_at,
pending_observed_title, project_id, conversation_origin, chatgpt_async_status
and trial_conversation_type. Therefore at least 19 distinct catalog fields are
represented in the packaged migration logic.

Related structures include local_thread_catalog_history_coverage with
host_id/scope/cursor/complete, scan checkpoint and scan-entry tables, sync
state, and thread_timeline_ledger with host_id/thread_id/sequence/record_id/
payload_json. This supports a local-thread/catalog architecture hypothesis but
does not establish an ordinary Chat-history acquisition channel.
