# Proposal: qa-contour-parity

## Motivation

Issue #1: the initial Go QA transfer omitted substantial already researched verification mechanisms from Brain CLI and Dreaming Worker. Restore deterministic layered quality evidence without depending on Codex.

## Current behaviour

The pilot uses Go tests, race, CRAP and curated mutation checks; native SpecD validation does not establish runtime diff coverage. The transferred graph analyzers exposed a missing go.mod design link and empty numeric relations.

## Proposed solution

Use native archive coverage, source-coordinate SSA/CFG/CRAP, independent graph and numeric certificate checks, reusable controls, and independently scoped external engines in hosted QA.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: existing verification requirement preserved.
  - Depends on (added): none

## Impact

QA and traceability only; no application behavior change.

## Open questions

None for deterministic QA transfer. Unsupported proof domains stay explicit.
