# Proposal: wsl-telemetry

## Motivation

Issue #13: preserve the tested local resource observer and make measurements reproducibly queryable without accessing account data.

## Current behaviour

The package inventory is a stable local projection. Resource observations were previously ad hoc.

## Proposed solution

Preserve the exact tested observer, fixture tests and instructions for deterministic replay of a frozen observation.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: existing requirements preserved.
  - Depends on (added): none

## Impact

Local experimental aggregate OS telemetry only. Not a history acquisition mechanism.

## Technical context

User requests local deterministic DuckDB and Parquet following Local Lab and Brain CLI, with logical equality on replay and no cloud transfer of local observations.

## Open questions

Live samples are non-atomic and depend on whether the application is running. History acquisition is outside scope.
