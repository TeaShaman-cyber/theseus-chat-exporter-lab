# Proposal: diagnostic-row-limit

## Motivation

Codex P2 in PR #20: a trailing newline is counted as a nonexistent event at the documented row cap.

## Current behaviour

The prospective count differs from the materialized rows.

## Proposed solution

Use the exact logical line count and test empty, exact-cap and over-cap input with and without a final newline.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: bounded diagnostic row count.
  - Depends on (added): none

## Impact

Local synthetic diagnostic projection only; no new data collection or deployment.

## Open questions

None for this bounded correction.
