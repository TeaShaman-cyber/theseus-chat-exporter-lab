# Proposal: strict-json-and-gate-closure

## Motivation

Exact head 4702cc9 review raised P2 duplicate members, unpaired surrogate escapes, absent manual SpecD diff base and GoProve source findings accepted as green.

## Current behaviour

Legacy Go decoder silently merges duplicate keys and replaces malformed Unicode escapes. Manual workflow lacks diff base, and external analysis accepts arbitrary GoProve findings.

## Proposed solution

Use the pinned Go 1.27.3 standard strict json/v2 input decoder, require all four string fields, fail closed on missing CI base, and distinguish positive fixture findings from zero-finding source acceptance.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: existing evidence identity and verification requirements preserved.
  - Depends on (added): none

## Impact

Bounded offline pilot and QA only; no provider acquisition.

## Open questions

Real provider schema, branches, attachments and raw capture remain Issue #3.
