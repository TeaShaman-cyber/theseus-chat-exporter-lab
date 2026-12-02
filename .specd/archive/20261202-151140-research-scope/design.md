# Design: research-scope

## Non-goals

No exporter implementation, replacement mobile client, private protocol reconstruction, credential access, automated account extraction or production ingestion. No repository rename or external publication.

## Affected areas

- `README.md` — laboratory purpose and research methods.
- `AGENTS.md` — research-first constraints and acceptance.
- `specs/export/core/spec.md` — native purpose and requirements delta.
- `specs/export/core/verify.md` — native verification delta.

## Approach

Retain the existing spec identifier and GitHub repository path for continuity. Existing adapters and measurements remain historical experiments. Apply normative deltas through native SpecD. Explicitly separate research evidence from production acquisition and distinguish a defect symptom from verified root cause.

## Evidence and testing

Inspect native previews, validate requirement/scenario linkage, complete native lifecycle and review committed documentation against Issue #16. Existing runtime QA remains unchanged.

## Spec impact

Changes the research objective and adds research evidence and upstream defect requirements; preserves identity and QA invariants.
