# Design: observer-batch-publication

## Non-goals

No live client instrumentation, deployment, cadence change or dependency change.

## Affected areas

- `experiments/wsl-log-projection/log_projection.py`: insertion only.
- Existing diagnostic fixture suite and research journal.

## Approach

Use parameterized batches of at most 512 rows, one transaction for table creation and publication. Keep the existing schema, constraints, full logical readback and bidirectional Parquet verification. On failure, leave the prior refresh destination unchanged. No timing threshold in CI.

## Evidence and testing

Compare synthetic 10,000 row baseline and candidate under identical runtime. Exercise multiple batches, remainder, NULL values and duplicate keys. Preserve existing optimized Python and whole fixture QA.

## Spec impact

Implements existing bounded projection, output custody and passive observability requirements without changing authority.
