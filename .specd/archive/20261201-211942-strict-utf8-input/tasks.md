# Tasks: strict-utf8-input

## 1. Reject malformed input

- [x] 1.1 Reproduce and repair silent UTF-8 replacement; test bounded input.
      cmd/chat-exporter/main.go
      (Req: Evidence identity and incompleteness)
- [x] 1.2 Kill the disabled validation mutants.
      qa/mutate.py
      (Req: Reproducible verification)
- [x] 1.3 Verify implementation head before native archive.
      cmd/chat-exporter/main_test.go
      (Req: Reproducible verification)

## Implementation evidence

- Implementation commit: 760f499acad358fd78757139a076286418406d1f.
- Hosted QA run 46747756064 completed successfully before archival. Nine PR checks passed; Sonar quality gate OK; exact implementation-head Codex review completed with no findings.
- RED/GREEN malformed UTF-8 controls and input-size boundary, Go vet/race, 11/11 curated mutations; 91.9% Go statement coverage.
- Go graph analysis and independent certificates; CodeQL coordinate parity; Gobra positive and semantic negative controls; GoProve reports zero findings in its supported scope.
- Archive successor must itself pass exact-head promotion checks. This receipt is not a claim that the later archive commit or PR has already been accepted.
