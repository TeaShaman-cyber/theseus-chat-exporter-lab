# Proposal: python-quality-baseline

## Motivation

Issue #23 found Python research modules missing from CRAP and Sonar. Owner approved retaining them.

## Current behaviour

Go-only reports do not represent the research modules. Five existing Python fixture suites run without coverage reporting.

## Proposed solution

Add language-labeled function metrics from pinned Radon and coverage.py, run existing suites with coverage, publish revision-scoped evidence, and import Python coverage into the project-specific Sonar scan.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: implements explicit polyglot QA scope for Python.
  - Depends on (added): none

## Impact

QA only. Separate Go experiment coverage remains a follow-up; no runtime modifications.

## Open questions

None for this bounded baseline.
