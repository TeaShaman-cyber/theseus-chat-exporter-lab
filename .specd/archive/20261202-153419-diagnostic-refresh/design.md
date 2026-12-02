# Design: diagnostic-refresh

## Non-goals

No raw log text in warehouse, permanent history archive, account extraction, client patching, cloud transfer, or privileged/system-wide scheduling.

## Affected areas

- `experiments/wsl-log-projection/log_projection.py` — unconditional parity/readback and row bound.
- `experiments/wsl-log-projection/refresh_diagnostics.py` — bounded refresh and atomic publish.
- `experiments/wsl-log-projection/test_refresh_diagnostics.py` — rollback, repeat refresh and optimized Python controls.
- `experiments/wsl-log-projection/theseus-chatgpt-diagnostics.service` — local oneshot unit.
- `experiments/wsl-log-projection/theseus-chatgpt-diagnostics.timer` — five-minute interval.
- `experiments/wsl-log-projection/README.md` — installation, query, retention and failure semantics.
- `.github/workflows/qa.yml` — optimized fixture QA.

## Approach

Serialize refreshes with a local lock, reject incomplete source reads, build and verify in a private temporary directory on the same filesystem, add a receipt and atomically replace the read-only destination. Preserve the last successful snapshot on pre-publication failure. Bound event rows to 100000 in addition to byte and file limits. Schedule a user-level oneshot at five minutes after completion; no WSL wakeup or linger changes.

## Evidence and testing

This SpecD change records source preservation and QA integration after a local pilot under Issue #21. Local tests were written before implementation and seven passed under optimized Python. The timer automatically ran successfully; independent read-only DuckDB count, source hash and receipt checks passed.

## Spec impact

No-op delta.
