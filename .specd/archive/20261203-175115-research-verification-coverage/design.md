# Design: research-verification-coverage

## Non-goals

No implementation, new access, client modification, data delivery or collector deployment.

## Affected areas

- `specs/export/core/spec.md` — journal and passive research requirements.
- `specs/export/core/verify.md` — explicit scenarios.

## Approach

Use native deltas. Keep the existing research-only authority boundary. Separate source feasibility under #22 from implementation; distinguish observable symptoms from causal claims.

## Evidence and testing

Validate native previews and canonical linkage. Review scenarios against the existing AGENTS and #17 review. Runtime verification of the proposed projection remains future research.

## Spec impact

Adds normative journal and passive research requirements and covers previously missing scenarios.
