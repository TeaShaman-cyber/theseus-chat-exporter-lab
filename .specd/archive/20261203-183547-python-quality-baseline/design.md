# Design: python-quality-baseline

## Non-goals

No runtime behavior change, production collection or rewrite; separate Go module remains pending.

## Affected areas

- `qa/python_crap.py` — revision-labeled function metric report.
- `qa/test_python_crap.py` — matching and missing evidence tests.
- `qa/python-quality.sh` — existing synthetic suites with coverage.
- `qa/python-quality.lock` — pinned QA dependencies.
- `.github/workflows/qa.yml` — evidence artifact and Sonar coverage import.
- `sonar-project.properties` — include research Python while excluding test and helper sources appropriately.
- `qa/README.md` — scope and commands.

## Approach

Match Radon function coordinates to coverage.py function regions by unique start line. Treat unmatched or zero-denominator regions as unknown; report line-based coverage as distinct from Go statement coverage. Explicitly classify tracked WSL Python modules; run fixture suites separately to avoid import collisions. Pass XML from exact-head CI to Sonar. Preserve Go QA and graph.

## Evidence and testing

RED/GREEN metric fixtures, existing synthetic suites, report census and actual Sonar analysis required for acceptance. No private artifacts.

## Spec impact

No new normative requirement; implements Explicit polyglot QA scope.
