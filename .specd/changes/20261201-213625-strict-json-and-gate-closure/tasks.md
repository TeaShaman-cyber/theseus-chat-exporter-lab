# Tasks: strict-json-and-gate-closure

## 1. Close review findings

- [x] 1.1 Strict decoder with malformed and valid input controls.
      cmd/chat-exporter/main.go
      (Req: Evidence identity and incompleteness)
- [x] 1.2 Fail-closed CI base and GoProve receipt gates, including negative controls.
      tools/dev/specd-check
      (Req: Reproducible verification)
- [ ] 1.3 Run implementation-head hosted QA before archiving.
      cmd/chat-exporter/main_test.go
      (Req: Reproducible verification)
