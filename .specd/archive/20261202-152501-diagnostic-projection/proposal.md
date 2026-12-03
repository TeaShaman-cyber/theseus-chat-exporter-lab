# Proposal: diagnostic-projection

## Motivation

Issue #19: query native client diagnostic observations locally rather than repeatedly scan raw text; support defect research #18.

## Current behaviour

One-off keyword counts conflate text mentions with header severity.

## Proposed solution

Preserve the tested local WSL diagnostic projection source and integrate synthetic fixtures into the existing QA step. The local observation contains only timestamp, parsed severity, allowlisted keyword categories, source digest and line position. No raw text or account history is copied to Git.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: existing evidence requirements preserved.
  - Depends on (added): none

## Impact

Research tooling only; no client or corpus behavior change.

## Open questions

Native diagnostic formatting and completeness are version-specific.
