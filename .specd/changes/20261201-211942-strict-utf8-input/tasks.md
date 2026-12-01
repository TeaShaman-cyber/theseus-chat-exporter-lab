# Tasks: strict-utf8-input

## 1. Reject malformed input

- [x] 1.1 Reproduce and repair silent UTF-8 replacement; test bounded input.
      cmd/chat-exporter/main.go
      (Req: Evidence identity and incompleteness)
- [x] 1.2 Kill the disabled validation mutants.
      qa/mutate.py
      (Req: Reproducible verification)
- [ ] 1.3 Verify implementation head before native archive.
      cmd/chat-exporter/main_test.go
      (Req: Reproducible verification)
