# Proposal: local-snapshot-adapter

## Motivation

Issue #3: replace the hardcoded synthetic witness with an offline tool accepting explicitly supplied local JSON snapshots.

## Current behaviour

The witness packages only a built-in synthetic capture.

## Proposed solution

Validate a documented manually prepared snapshot format, preserve raw bytes, isolate each capture by its hash, reject malformed or ambiguous input, and verify against the pinned Session Search importer.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: existing requirements preserved.
  - Depends on (added): none

## Impact

Experimental offline adapter only.

## Open questions

Acquisition and production corpus admission remain unresolved.
