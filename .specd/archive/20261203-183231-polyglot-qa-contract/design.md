# Design: polyglot-qa-contract

## Non-goals

No immediate rewrite, deployment, language removal or new access.

## Affected areas

- `AGENTS.md` — language routing.
- `specs/export/core/spec.md` — architecture and QA scope.
- `specs/export/core/verify.md` — acceptance scenarios.

## Approach

Use native deltas and preserve all existing research requirements. Extend QA in a subsequent bounded implementation change. Go remains primary, Python remains available; migrate by parity.

## Evidence and testing

Inspect previews, paired headings and native validation; no claim that future QA has already been implemented.

## Spec impact

Adds two normative requirements.
