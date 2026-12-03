# Design: portable-go-quality

## Non-goals

No application changes, new acquisition paths, deployment or new graph engine.

## Affected areas

- `qa/crap.py` — optional analysis roots, preserve existing core CSV.
- `.github/workflows/qa.yml` — separate Go coverage and CRAP artifact.
- `qa/CONTOUR.md` — explicit measured/excluded scope.

## Approach

Reuse gocyclo and native Go statement coverage in the separate module. Keep core graph input unchanged. Report the separate module identity and revision in CI artifacts. Unmatched coverage remains unknown. Preserve existing tests, fuzzing and mutation checks. Sonar scope integration will be separately verified; no claim of graph coverage.

## Evidence and testing

Run the existing Go race/coverage suite, verify both CSV reports against their module paths and preserve graph input. Check original default invocation and explicit module root.

## Spec impact

Implements the existing Explicit polyglot QA scope requirement.
