# Design: qa-contour-parity

## Non-goals

No application/provider/account change, new network acquisition or external publication of histories. No full Go proof or false claims from empty evidence.

## Affected areas

- `go.mod` — initial Go 1.27.3 module declaration from PR #2, explicitly linked here to its core verification requirement; unchanged in this correction.
- `tools/specd/check-diff.py` — native exact committed archive and design-path validation.
- `tools/specd/check-changes.py` — native lifecycle consistency.
- `tools/dev/specd-check` — deterministic native verification entrypoint.
- `qa/codegraph/numeric_report.py` — in-memory result composition, explicit absent subjects and bounded-model outcomes.
- `qa/codegraph/run.sh` — source-scoped graph, independent checks and exact source evidence.
- `.github/workflows/qa.yml` — pinned hosted deterministic QA.

## Approach

Port reusable QA implementation and synthetic controls from Brain CLI be7fff5f5f702f8c5f0f76b81af8b74bcc6b036d with MIT attribution and Dreaming Worker 723c085ab382b1a3a7697ab5815f63c209286e77. Never inherit historical application results as current evidence. Keep tool modules out of application coverage. Preserve source-coordinate identities, independent closure and loop checks, opaque effects and unknown sites. The initial arithmetic pipeline has empty field/load/sink relations; the JSON adapter consumes the same verified analysis functions without treating empty CSVs as safety evidence.

## Evidence and testing

Native diff guard must reject a runtime diff with missing fresh archived coverage. Graph and analyzer tests, cross-package coverage, certificate replay and Lean graph theorem checks. External engines remain separate independently interpreted evidence.

## Spec impact

No-op delta; existing verification requirement remains authoritative.
