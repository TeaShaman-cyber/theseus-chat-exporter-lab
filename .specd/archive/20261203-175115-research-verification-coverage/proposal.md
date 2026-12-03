# Proposal: research-verification-coverage

## Motivation

Issues #16 and #22: close Codex review gaps in PR #17 and make passive desktop observability research verifiable without additional inference cost.

## Current behaviour

Research scope is specified but conclusive results, diagnostic boundaries and the durable journal have insufficient canonical verification. The observatory direction is recorded in #22 but not in the requirements.

## Proposed solution

Add explicit research journal and passive metadata research requirements, and scenarios for conclusive evidence, candidate defects, diagnostic boundaries, missing observations, privacy and cost.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: research evidence, journal, passive observation and corresponding verification.
  - Depends on (added): none

## Impact

Specification and verification only. No runtime, privilege, live instrumentation, collection or external delivery changes.

## Technical context

The owner agreed to use normal ChatGPT work as a natural observational study. Distinguish client-visible observations from inference and renderer/transport hypotheses. #19/#21 local diagnostic experiments are separate from implementation of a future adapter.

## Open questions

Supported source coverage remains a research question in #22; no runtime design choice is needed for this specification-only change.
