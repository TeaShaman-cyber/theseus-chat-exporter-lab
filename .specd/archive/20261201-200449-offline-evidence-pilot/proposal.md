# Proposal: offline-evidence-pilot

## Motivation

Issue #1: Session Search needs reproducible evidence acquisition experiments without risking real account access.

## Current behaviour

The repository has no exporter implementation or measured Go QA.

## Proposed solution

Implement a minimal deterministic offline reconciliation pilot with explicit identity and conflict handling; exercise the initial QA stack on synthetic inputs.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: implement the existing offline and provenance requirements without changing them.
  - Depends on (added): none

## Impact

A small Go package and CLI, synthetic tests and reproducible QA. No production or provider access.

## Technical context

Use Go, SpecD and the Brain CLI QA methodology. Keep acquisition separated from processing.

## Open questions

None for the offline pilot. Live acquisition is outside this change.
