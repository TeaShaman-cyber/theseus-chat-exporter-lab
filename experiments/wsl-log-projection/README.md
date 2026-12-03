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

## Automatic refresh (#21)

Use the version-pinned Python environment and source under
`~/theseus-chatgpt-observatory/log-projection` (see the unit paths).
Create the private warehouse directory, copy the two provided unit files into
`~/.config/systemd/user/`, reload the user manager and enable the timer:

    mkdir -p -m 700 ~/theseus-chatgpt-observatory/log-projection/warehouse
    systemctl --user daemon-reload
    systemctl --user enable --now theseus-chatgpt-diagnostics.timer

The timer schedules the first refresh after three seconds and subsequent
refreshes five minutes after completion. WSL and its user manager must be
running; no host wakeup, linger or elevated privilege is configured.
Stop collection with
`systemctl --user disable --now theseus-chatgpt-diagnostics.timer`.

Read `warehouse/diagnostics.duckdb` with read_only=True. The
`refresh_receipt` table records source scan time, source/code digests, event and
file counts. Cast captured_at to VARCHAR for minimal Python environments
without pytz. Check systemd service Result and LastTriggerUSec and compare the
receipt's age before interpreting results.

Each refresh checks stable source reads, rejects incomplete source scans and
limits rows to 100000; oversized or incomplete individual lines remain marked
unknown. Publication is an atomic replacement of the verified single
database, so a failed pre-publication refresh retains the last good result.
Original vendor logs are untouched. This is a current projection of retained
native logs, not a cumulative archive: events removed by vendor log rotation
may disappear on refresh. Temporary projection files are cleaned after the
run. No repeated snapshot accumulation. Data stays local and private.

The first installed timer execution completed successfully on 2026-12-02
15:32:40 UTC. Independent read-only verification found 1415 rows, 11 stable
source files, matching code hashes, and file mode 0600. Seven tests passed
with Python -O, including rollback and a negative readback control.

Output custody: select an existing operator-owned private parent (no group/other permissions and no symlinked parent components). Snapshot outputs must be new paths; the refresh destination must be a regular operator-owned single-link file when it already exists, outside the source directory. The private parent is a trusted same-user workspace, not isolation from hostile processes of that user. The existing timer is not updated by this repository change.
