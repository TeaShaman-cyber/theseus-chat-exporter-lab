# Proposal: diagnostic-output-custody

## Motivation

Issues #19/#21 and PR #20 have Sonar output-path and regex findings. Bound the operator-owned output boundary without expanding collection authority.

## Current behaviour

Output parent privacy is not explicitly checked and header separator matching allows unnecessary backtracking.

## Proposed solution

Require an existing private operator-owned output parent; reject unsafe output types and preserve atomic replacement. Use non-backtracking separators with equivalent header grammar. Verify GHAS and Sonar independently.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: local output custody.
  - Depends on (added): none

## Impact

Local output safety only; no live collection or deployment.

## Open questions

Scanner acceptance must be observed on the new head.
