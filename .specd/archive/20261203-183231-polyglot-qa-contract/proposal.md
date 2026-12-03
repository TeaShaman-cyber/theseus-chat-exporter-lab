# Proposal: polyglot-qa-contract

## Motivation

Owner approved Go-first architecture and retained Python research code in #23. Existing CRAP and Sonar cover only the Go core.

## Current behaviour

Research modules have grown outside the original QA scope.

## Proposed solution

Specify language roles, differential migration and explicit language-specific quality evidence.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: language architecture and quality scope.
  - Depends on (added): none

## Impact

Normative documentation; no runtime replacement or collection changes. Implementation of expanded QA follows separately under #23.

## Open questions

None for the architecture contract.
