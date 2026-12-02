# Native desktop diagnostic projection (#19)

Local research instrument for issue #18. No account data collection or production ingestion. It reads existing .log files; does not redirect or modify the vendor logger. The original files remain authoritative.

Use Python 3.12 and DuckDB 1.5.5 from the pinned ../wsl-inventory/requirements.lock. Run inside a private local working directory:

    python -m unittest -v test_log_projection
    python log_projection.py ~/.local/state/codex/logs snapshot-a snapshot-b

Choose two new output directories for each capture. Both snapshots replay the same frozen sanitized observation; replay equality is not evidence that the live log directory remained unchanged. Query diagnostics.duckdb read-only:

    SELECT severity, count(*) FROM events GROUP BY ALL;
    SELECT event_time, categories, source_id, line_no FROM errors ORDER BY event_time;
    SELECT severity, count(*) FROM events
    WHERE contains(categories,'conversation') GROUP BY ALL;

source_files contains hashed relative-path identifiers and captured byte digests; events retains line ordinals, parsed UTC timestamps, header severity, allowlisted keyword categories, and parse state. Keyword mentions do not prove causal relationships or error severity. Unknown, incomplete and oversized lines are explicitly marked. Original text, identifiers from message payloads and private endpoint details are not emitted. The captured source hash is not a guarantee of immutable original files. Metadata stability is a limited observation, not an atomic filesystem snapshot.

Limits: 128 regular .log files, 8 MiB per file, 64 MiB total, 64 KiB classified line limit. The current pilot materializes rows in memory; do not treat it as a production-scale collector. Skipped files/lines limit coverage. Source/test code and synthetic fixtures only in Git. Generated data stays local. A missing manifest marks an incomplete build.

Observed WSL verification: five synthetic tests passed after two RED/GREEN iterations; native local snapshot and replay manifests matched; DuckDB/Parquet bidirectional row parity passed. Raw observations and logs were not transported to the repository.
