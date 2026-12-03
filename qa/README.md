# QA baseline

Methodology references: Dreaming Worker at 723c085ab382b1a3a7697ab5815f63c209286e77 (SpecD); Brain CLI at 2ddcdbb864315ac199c1f7a5086f19a47938dedd (Go race/vet, CRAP using statement coverage, isolated curated mutants, Sonar OIDC). Brain CLI issues #36/#37 document candidate independent formal and static analysis engines. Lean, CodeQL, GoProve and Gobra are later risk-proportional research, not a blanket proof claim.

Go 1.27.3. SpecD CLI 0.2.0 with schema-std 0.1.1 and locked dependencies. Native validation: `./tools/specd/install`, then `./tools/specd/node_modules/.bin/specd --config specd.yaml spec validate --all` (Node 22).

Runtime QA becomes executable with the first Go implementation. CRAP uses cyclomatic complexity and Go statement coverage; it is advisory, never a proof. Curated mutation witnesses are not a whole-repository score. Sonar OIDC must be provisioned and independently verified before claiming an analysis.

Current pilot: `go vet ./...`, `go test -race -coverprofile=coverage.out ./...`, `go test ./internal/evidence -run '^$' -fuzz FuzzReconcileIdempotent -fuzztime 5s`, `python3 qa/crap.py coverage.out crap.csv`, `python3 qa/mutate.py`. Mutants target identity, conflict, exact replay and false completeness. A compile error is not a killed mutant.

Example (synthetic only): `printf '%s' '[{"source":"fixture","conversation":"c","message":"m","text":"hello"}]' | go run ./cmd/chat-exporter`. The output is not an authoritative account export. Conflicts fail closed; raw inputs remain with their owner. JSON schema hardening, bounded streaming, artifact hashes and adapter-specific formats remain subsequent work.

## Python research QA (#23)

Go remains primary; the existing Python research instruments are retained. Run on Python 3.12, Linux x86_64 with `python3.12 -m venv .venv-wsl-semantic`, `.venv-wsl-semantic/bin/python -m pip install --only-binary=:all: --require-hashes -r qa/python-quality.lock`, then `qa/python-quality.sh .venv-wsl-semantic/bin/python reports/python-quality` (new output directory). All WSL fixture suites run separately and produce coverage.py statement-line coverage, Radon 6.0.1 complexity and advisory per-function CRAP sorted by risk. Coordinate matching uses unique start line and function basename; unavailable or ambiguous measurements stay UNKNOWN. The Python CSV is separate from the Go statement-coverage CSV; do not aggregate the two bases. CI publishes revision and tool versions and imports the exact-head Cobertura XML into SonarCloud. No raw client artifacts are used. Scope is tracked direct Python modules under `experiments/wsl-*`, excluding `test_*.py`; separate portable-boundary Go and helper QA code are not measured by this contour yet (#23 remains open). Go graph/CRAP overlay is unchanged. Actual Sonar gate verification remains distinct from scanner success (#4).
