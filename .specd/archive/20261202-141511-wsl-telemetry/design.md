# Design: wsl-telemetry

## Non-goals

No account access, conversation acquisition, private interfaces, network traffic, profile data, process arguments, or application modification.

## Affected areas

- `experiments/wsl-telemetry/telemetry.py` — aggregate OS resource observer and deterministic replay.
- `experiments/wsl-telemetry/test_telemetry.py` — synthetic fixture tests.
- `experiments/wsl-telemetry/README.md` — reproduction, scope and limitations.
- `experiments/wsl-telemetry/.gitignore` — generated data exclusions.

## Approach

Use ordinary OS memory counters and aggregate named process observations. Separate capture from replay, preserve nulls for incomplete totals, use a fresh output directory and produce DuckDB, Parquet, and a final manifest. Reuse the existing WSL inventory platform-specific DuckDB lock. Transfer only tested source and tests; verify exact source digests.

## Evidence and testing

Four RED/GREEN tests in WSL, actual local capture and deterministic replay, independent database and Parquet parity readback, package version equality against the inventory manifest. No live observation is included in Git. Capture is not atomic; process counts are observed matches, not proof of global absence, and RSS may double-count shared pages. PSS is preferable for aggregate memory estimates.

## Spec impact

No-op delta: unchanged core semantics.
