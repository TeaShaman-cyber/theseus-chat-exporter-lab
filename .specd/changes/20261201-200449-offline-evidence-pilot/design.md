# Design: offline-evidence-pilot

## Non-goals

No network, live account, browser automation, provider requests, production ingestion, or private histories in Git.

## Affected areas

- `internal/evidence/observation.go` — deterministic source/conversation/message identity and exact duplicate versus conflicting text.
- `internal/evidence/observation_test.go` — table tests, fuzz seeds and conflict/identity witnesses.
- `cmd/chat-exporter/main.go` — local synthetic JSON input to a portable JSON result, no account integration.
- `cmd/chat-exporter/main_test.go` — CLI I/O and malformed input tests.
- `qa/crap.py` — advisory cyclomatic complexity plus statement coverage.
- `qa/mutate.py` — isolated single-site mutants, baseline/compile/test checks.
- `.github/workflows/qa.yml` — Go, SpecD and Sonar CI.

## Approach

Use a struct key with source, conversation and message identifiers. Reject absent identity or conflicting text explicitly; deduplicate exact repeated observations. Preserve accepted input order. The output is an offline evidence projection, not a completeness assertion about an account. No implicit inference or external dependency in the Go runtime.

## Evidence and testing

TDD on synthetic fixtures, vet, race and coverage. Pin gocyclo and use isolated curated mutants; report compile failures and surviving mutants distinctly. Sonar OIDC is advisory until provisioned and observed. Native SpecD validation is a structural check, not a semantic proof.

## Spec impact

No-op delta: implements an initial subset of the existing requirements.
