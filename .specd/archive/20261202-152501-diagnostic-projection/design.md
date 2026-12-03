# Design: diagnostic-projection

## Non-goals

No raw log text in the projection, account extraction, private protocol inspection, production writes, or continuous collector.

## Affected areas

- `experiments/wsl-log-projection/log_projection.py` — preserved local research tool.
- `experiments/wsl-log-projection/test_log_projection.py` — synthetic controls.
- `experiments/wsl-log-projection/README.md` — reproducibility and limitations.
- `.github/workflows/qa.yml` — synthetic fixture QA.

## Approach

Read bounded regular .log files from the explicitly selected diagnostic directory without changing them. Classify header severity separately from allowlisted body keywords. Retain hashed file identity, captured byte digest and line ordinal; flag incomplete, oversized, unreadable and changed observations. Freeze the sanitized observation and replay it into two independent DuckDB/Parquet snapshots. Retain local outputs only.

## Evidence and testing

The local experiment was implemented with RED/GREEN tests before this repository integration change. Preserve exact tested source bytes by hash; verify synthetic tests in the pinned QA environment. Native SpecD archive records the subsequent source preservation and CI integration, not a retroactive claim of design-before-local-experiment.

## Spec impact

No-op delta.
