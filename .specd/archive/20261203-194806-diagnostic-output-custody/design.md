# Design: diagnostic-output-custody

## Non-goals

No live client access, new collection, deployment, scanner suppression or hostile same-user sandbox.

## Affected areas

- `experiments/wsl-log-projection/log_projection.py` — private output parent and header separators.
- `experiments/wsl-log-projection/refresh_diagnostics.py` — output type and lock checks.
- Existing synthetic test suites, README and QA contour.

## Approach

Validate local output parent ownership and permissions before any write, reject symlink components, preserve fixed artifact names and atomic refresh. Use possessive separators in Python 3.12. Record actual Sonar and GHAS findings separately from successful scan execution.

## Evidence and testing

RED/GREEN synthetic output custody tests, header grammar fixtures, optimized Python and existing QA. No claims of scanner resolution until exact-head results.

## Spec impact

Adds private output custody requirement.
