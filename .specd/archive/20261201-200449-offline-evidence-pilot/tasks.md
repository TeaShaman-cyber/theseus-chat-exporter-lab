# Tasks: offline-evidence-pilot

## 1. Implement synthetic evidence boundary

- [x] 1.1 Test and implement deterministic identity, deduplication and conflict rejection.
      internal/evidence/observation.go
      (Req: Evidence identity and incompleteness)
- [x] 1.2 Test and implement local JSON I/O with explicit offline provenance.
      cmd/chat-exporter/main.go
      (Req: Offline source boundary)

## 2. Establish QA

- [x] 2.1 Run Go vet, race tests, coverage, advisory CRAP and isolated mutation witnesses.
      qa/mutate.py
      (Req: Reproducible verification)
- [x] 2.2 Verify native SpecD and hosted CI status without claiming unexecuted analysis.
      .github/workflows/qa.yml
      (Req: Reproducible verification)
