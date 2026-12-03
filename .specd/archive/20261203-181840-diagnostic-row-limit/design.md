# Design: diagnostic-row-limit

## Non-goals

No collection, scheduling, privacy or deployment change.

## Affected areas

- `experiments/wsl-log-projection/log_projection.py` — exact logical count.
- `experiments/wsl-log-projection/test_log_projection.py` — boundary regressions.

## Approach

Count newline separators plus one only if the final nonempty line is unterminated. Keep the existing fail-closed limit and rollback behavior.

## Evidence and testing

RED then GREEN using synthetic fixtures, full optimized Python suite, and native SpecD validation.

## Spec impact

Explicit bounded diagnostic projection requirement.
