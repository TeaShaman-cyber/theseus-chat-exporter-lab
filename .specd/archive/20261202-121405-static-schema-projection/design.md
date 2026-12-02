# Design: static-schema-projection

## Non-goals

No reading of the actual user SQLite database, chat rows, profile storage, credentials, browser storage or network. No claim that a static table/column exists at runtime or belongs to ordinary Chat history.

## Affected areas

- experiments/wsl-semantic/semantic.py — package identity stability gate.
- experiments/wsl-semantic/test_semantic.py — package-change and ordering controls.
- experiments/wsl-schema/schema_static.py — deterministic static schema extractor.
- experiments/wsl-schema/test_schema_static.py — synthetic parser/projection controls.
- experiments/wsl-schema/README.md — real WSL acceptance and evidence limits.
- .github/workflows/qa.yml — clean fixture QA for the schema extractor.

## Approach

For semantic projection, read package identity before collection and after derived tables are complete; reject before manifest if version, declared-control hash or package metadata fingerprint changed.

For schema projection, scan only package-owned app build JS files extracted through the already tested ASAR reader. Accept CREATE TABLE only when Python sqlite3 can parse it, preserve distinct migration-era table schemas with a canonical schema hash, dynamically discover the minified addColumnIfMissing helper, accept only literal helper arguments, collect exact migration IDs and static index-to-table relations, and reject dynamic template statements. Store only derived metadata in DuckDB/Parquet. Compare every table bidirectionally with EXCEPT ALL, reopen read-only, hash the extractor at start/end and write manifest last.

## Evidence and testing

Semantic: synthetic package-change/source-change controls plus two real WSL replays with byte-identical manifests and unchanged nine table hashes.

Schema: six synthetic tests including parser validation, dynamic-argument rejection, English-prose negative control, deterministic replay, DuckDB/Parquet parity, no-overwrite and source-change rejection. Real WSL acceptance requires two byte-identical manifests for package 26.1123.92249.

## Spec impact

No-op delta: core semantics unchanged.
