# Tasks: qa-contour-parity

## 1. Restore deterministic QA

- [x] 1.1 Port and exercise generic Go SSA and graph analyzers and controls.
      qa/codegraph/main.go
      (Req: Reproducible verification)
- [x] 1.2 Reproduce missing Go module trace and numeric empty-relation failure; implement and test the JSON numeric report.
      qa/codegraph/numeric_report.py
      (Req: Reproducible verification)
- [x] 1.3 Establish native diff guard and repeatable local/hosted QA entrypoint.
      tools/dev/specd-check
      (Req: Reproducible verification)
