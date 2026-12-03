# Proposal: portable-go-quality

## Motivation

Issue #23 identified a separate Go module not covered by the CRAP report.

## Current behaviour

Native synthetic Go tests already run, but complexity and coverage reporting is scoped to the core module.

## Proposed solution

Reuse the existing pinned Go metric tool with explicit source scope. Publish a separate report for the offline synthetic module, and preserve the core graph consumer format.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: implements Explicit polyglot QA scope.
  - Depends on (added): none

## Impact

QA only. No runtime, data acquisition or deployment changes.

## Open questions

Sonar acceptance is verified separately on exact head.
