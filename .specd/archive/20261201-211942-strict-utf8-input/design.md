# Design: strict-utf8-input

## Non-goals

No network, real history, provider acquisition or new corpus admission. Do not claim full JSON semantic validation.

## Affected areas

- `cmd/chat-exporter/main.go` — bounded raw input and strict UTF-8 validation before decoding.
- `cmd/chat-exporter/main_test.go` — malformed identity/text, valid replacement rune, input length and read failure controls.
- `qa/mutate.py` — curated witnesses against disabled UTF-8 and size checks.

## Approach

Read at most limit+1 bytes (pilot limit 8 MiB), check read error and size, check utf8.Valid, then reuse the existing decoder and reconciliation. Valid U+FFFD must remain valid; malformed bytes must never be normalized into it. No output before successful validation. The cap bounds read allocation, not every decoder allocation. Future real export adapters need streaming strict parsers and explicit resource budgets.

## Evidence and testing

RED then GREEN regression tests, mutation controls, full QA on implementation commit before archive, final exact-head QA before promotion. Native archive completion is not final PR acceptance.

## Spec impact

No-op delta: implements existing evidence identity requirement.
