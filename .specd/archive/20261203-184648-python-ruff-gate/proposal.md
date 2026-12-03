# Proposal: python-ruff-gate

## Motivation

Owner requested reuse of existing QA practices under #23; Ruff was missing although all tracked Python passes the cookbook correctness profile.

## Current behaviour

Python tests and CRAP run in CI, but no static Python lint gate or explicit toolchain continuity requirement exists.

## Proposed solution

Pin and run the donor Ruff correctness profile on tracked Python before fixture tests; record wider lint debt and other toolchain gaps rather than bulk reformatting.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: QA toolchain continuity and static correctness.
  - Depends on (added): none

## Impact

QA only; no runtime behavior change.

## Open questions

None for the correctness subset; remaining toolchain adoption is tracked in #23.
