# WSL static search wiring projection — issue #7

Deterministic offline projection of the package-owned wiring between the
ChatGPT history catalog, search namespaces and UI search route literals.

This layer reads application ASAR entries through the already accepted
integrity reader. It does not open the user's SQLite database or browser
profile, make a provider request, inspect credentials, or capture runtime
traffic.

## What is projected

Five derived tables are written to local DuckDB and Parquet:

- catalog_sources — the unique package source whose hostKind is chatgpt;
- source_endpoints — normalized list/project-list/batch/project-lookup routes;
- catalog_mapper_fields — top-level fields written into the catalog entry;
- search_key_prefixes — bounded exact ChatGPT/Codex/local/remote namespaces;
- ui_search_routes — exact conversations/search and global/search literals.

The parser fails if the ChatGPT batch history flag is dynamic rather than
silently guessing it. Every table is compared in both directions with
EXCEPT ALL, the database is reopened read-only, package identity and extractor
source are checked for mid-run change, and manifest.json is written last.

## Reproduce

From experiments/wsl-search, using the accepted hash-pinned DuckDB environment:

    PYTHONPATH=../wsl-semantic python -m unittest -v test_search_static
    PYTHONPATH=../wsl-semantic python search_static.py search-a
    PYTHONPATH=../wsl-semantic python search_static.py search-b
    cmp search-a/manifest.json search-b/manifest.json

Generated DuckDB/Parquet snapshots stay local and are ignored by Git.

## Accepted WSL observation: package 26.1123.92249

Extractor SHA256:
abe9304e0916a2fe0dfa9a1b3a17fa3116a034068662e1576ef109fcf244e2ab

Test SHA256:
cd36a26e963be30cab918b74048966e5a2137fafb03bfe1cbfd435c2c0dde7bd

Six fixture tests PASS. Two independent real-package runs produced
byte-identical manifests and Parquet parity PASS.

| table | rows | logical SHA256 |
| --- | ---: | --- |
| catalog_sources | 1 | 8bed5858e5ce8d6f325ec77f803f822c7e69fbd9a90ecdbb5a3e24af064d3669 |
| source_endpoints | 4 | cd25631ac7778b36443c34380a758cfe0d42a427df45ff0017d8d3685863acf2 |
| catalog_mapper_fields | 11 | eea9777f33c9a2ce13cd2911ead770f4dca3a0c3be454ff4b4a3e0eab09eb4ca |
| search_key_prefixes | 30 | a2ad2af3d4de8bdae1f2c9d4cde73782ae7c5b2ccc86988f7f2903fa53036001 |
| ui_search_routes | 18 | 3970e2c0e8a075e64bddd4271c74cd085c732240e048604a09c221fab7534226 |

The unique ChatGPT catalog source maps exactly these entry fields:
asyncStatus, conversationOrigin, displayTitle, hostId, projectId,
sourceCreatedAt, sourceKind, sourceRecencyAt, sourceUpdatedAt, threadId and
trialConversationType.

Its normalized endpoint evidence is:

- POST /conversations/batch with include_full_history false;
- /conversations?{query};
- /gizmos/{project}/conversations?{query};
- /conversation/{id}, used by the static project-id lookup path.

The dedicated chat-search worker contains all six bounded key namespaces:
chatgpt:conversation:, chatgpt:project:, codex:project:,
codex:thread:local:, codex:thread:remote: and client-new-thread:.

The exact /conversations/search UI route literal occurs in one webview asset;
the exact /global/search literal occurs in seventeen webview assets.

## Evidence boundary

These are static package relationships. They support a multi-source search
architecture and a metadata-only local ChatGPT catalog, but they do not prove
that a route is callable, that a static branch executes, or that ordinary
ChatGPT message bodies are persisted locally. In particular, the projected
catalog mapper contains no message-body or conversation-tree field.
