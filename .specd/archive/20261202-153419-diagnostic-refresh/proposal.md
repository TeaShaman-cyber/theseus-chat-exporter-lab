# Proposal: diagnostic-refresh

## Motivation

Owner requests automated refresh of the local diagnostic warehouse in #21. PR #20 review also identifies optimization-disabled parity checks.

## Current behaviour

Manual snapshots only; assertions can be removed with Python optimization.

## Proposed solution

Use a user systemd timer and verified atomic local DuckDB replacement. Retain the last good database on failure. Enforce parity and readback unconditionally. Keep the vendor logger unchanged.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: existing evidence requirements preserved.
  - Depends on (added): none

## Impact

Bounded local diagnostics only. No account extraction or corpus writes.

## Open questions

Retention across vendor log rotation is not established by this refresh.
