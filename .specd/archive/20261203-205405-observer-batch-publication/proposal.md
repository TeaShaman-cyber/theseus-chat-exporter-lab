# Proposal: observer-batch-publication

## Motivation

E490 refresh takes 65–76 seconds for about 10,000 rows (#22). A synthetic baseline on exe.dev took 39.589 seconds for publication versus 0.134 seconds for scanning.

## Current behaviour

DuckDB receives one insert per row in autocommit mode.

## Proposed solution

Use bounded parameterized batches in an explicit transaction, retain the same logical rows, schema, constraints, readback and Parquet checks. Measure synthetic performance independently.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: passive observability research, bounded diagnostic projection, private diagnostic output custody.
  - Depends on (added): none

## Impact

Local diagnostic publication only. No live deployment, new dependencies or client modifications.

## Open questions

E490 performance after a separately verified installation remains unknown.
