# Design: python-ruff-gate

## Non-goals

No bulk reformat, behavioral changes, new access or claim of complete lint/type/mutation parity.

## Affected areas

- `qa/python-quality.lock` — pin Ruff wheel.
- `qa/python-quality.sh` — tracked Python correctness gate.
- `qa/CONTOUR.md` — toolchain census and debt.
- `specs/export/core/spec.md` — normative continuity requirement.
- `specs/export/core/verify.md` — scenario.

## Approach

Reuse cookbook E9,F63,F7,F82, check git-tracked Python paths only, fail on nonzero. Record remaining adoption work in #23. Preserve native SpecD archive and generated JSON bytes.

## Evidence and testing

Run actual Ruff against all tracked files, negative control in temporary synthetic file, existing Python QA and native SpecD validation.

## Spec impact

Adds one continuity requirement.
