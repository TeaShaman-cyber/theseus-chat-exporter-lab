# Proposal: research-scope

## Motivation

Issue #16 records the owner's explicit decision to study the official client rather than build an exporter. Secondary outcome: reproducible upstream defect reports.

## Current behaviour

The README and core purpose frame the laboratory around history acquisition and portable evidence for Session Search.

## Proposed solution

Make architecture and local data availability research the objective. Preserve existing experimental artifacts and provenance requirements. A negative or unknown result is valid; neither a working exporter nor an alternative client is required.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: research purpose, boundaries and upstream defect evidence.
  - Depends on (added): none

## Impact

Documentation and acceptance criteria only; no runtime behavior, privilege, or production data changes.

## Open questions

Actual history availability and defect causes remain research questions, not prerequisites to this scope decision.
