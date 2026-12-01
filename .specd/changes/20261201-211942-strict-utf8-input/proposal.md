# Proposal: strict-utf8-input

## Motivation

PR #2 review and Issue #3 reproduce a false duplicate: malformed bytes ff and fe in two distinct JSON message IDs decode to the same replacement character.

## Current behaviour

Go JSON decoder replaces malformed UTF-8 without reporting failure.

## Proposed solution

Validate raw bytes before decoding; bound the pilot document size, propagate input read errors, and emit no projection on rejected input. This is not a full provider-format validator.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: existing evidence-identity requirement preserved.
  - Depends on (added): none

## Impact

Offline synthetic pilot only. Invalid UTF-8 and oversized documents fail closed.

## Open questions

Duplicate JSON keys, escaped lone surrogates, missing text distinction and full provider-format adapters remain Issue #3.
