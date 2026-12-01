# Design: strict-json-and-gate-closure

## Non-goals

No live account, provider request or production ingestion. No claim that bounded pilot observation format is a provider export format.

## Affected areas

- `cmd/chat-exporter/main.go` — json/v2 strict input decoding, required string fields, bounded read; existing result format unchanged.
- `cmd/chat-exporter/main_test.go` — malformed and valid Unicode, duplicate/escaped keys, missing/null fields, exact names.
- `qa/mutate.py` — strict parser and required-field mutation controls.
- `tools/dev/specd-check` — fail closed in CI without explicit diff base.
- `qa/external-engines/check_goprove.py` — exact positive fixture and source acceptance.
- `.github/workflows/qa.yml` — required manual base SHA and deterministic gate tests.

## Approach

Use standard json/v2 on pinned Go 1.27.3 with explicit duplicate-name/invalid-UTF8 rejection, case-sensitive known keys. Pointer strings preserve missing/null versus empty. Do not retain a redundant UTF-8 check that hides a surviving mutant. Keep 8 MiB pilot cap and original result encoder. Manual dispatch requires base SHA; hosted invocation cannot skip diff validation. GoProve source requires exit 0 and exactly one zero-finding summary; pinned fixture requires exit 1 and 2 bugs/3 warnings as positive control. Semantic absence is not whole-program proof.

## Evidence and testing

RED/GREEN malformed JSON and QA negative controls. Check implementation SHA with hosted QA before archive; final exact-head acceptance is separate.

## Spec impact

No-op delta implementing existing requirements.
