# QA contour and provenance

- Brain CLI generic QA: TeaShaman-cyber/brain-cli@be7fff5f5f702f8c5f0f76b81af8b74bcc6b036d (branch qa/mixed-custody, MIT). Preserved under qa/LICENSE-MIT-BrainCLI. Source-specific cache/model fixtures and hardcoded provider sinks are not exporter contracts.
- Dreaming Worker SpecD archive guard: TeaShaman-cyber/theseus-dreaming-worker@723c085ab382b1a3a7697ab5815f63c209286e77 (Apache-2.0), protected paths adapted to Go.
- Go 1.27.3; gocyclo 0.6.0; x/tools 0.53.0; DuckDB 1.5.5; Lean pinned by qa/lean-toolchain. Native SpecD CLI 0.2.0 and schema-std 0.1.1.

| Layer | Reproduction / evidence |
|---|---|
| SpecD requirements and verification | specd-check, active lifecycle and fresh exact committed archive coverage for protected Go runtime/dependency diffs |
| Runtime tests | vet, race, cross-package statement coverage, fuzz, curated mutation controls; CRAP per source coordinate (advisory) |
| SSA/CFG/def-use | codegraph/run.sh, source census, SQL endpoint integrity and a negative control |
| Static/possible calls, algorithms, effects | independent closure, Lean graph certificates, SCC/shortest paths, finite effect fixpoint; opaque calls stay opaque |
| Resource/error flow and Sonar adaptations | SQL typed evidence and positive/negative fixture controls; not a replacement for SonarCloud |
| Dispatch, provenance, matched calls, reaching definitions | dependency-body projection parity, independent Python and Lean graph checks; unsupported aliases remain unknown |
| Arithmetic, fields, symbolic paths, induction | numeric_report.py uses the donor analysis functions directly with explicit empty-relation outcomes; replay actual Go machine arithmetic and independently verify extracted unit/relational certificates; does not execute the donor's nonempty-CSV-only numeric SQL report path |
| SonarCloud | actual OIDC analysis and exact-head quality gate; no code review substitution |
| External engines | separately scoped hosted CodeQL/GoProve/Gobra evidence; see external workflow/receipts, not whole-Go proofs |

The codegraph output is derived, scoped to build-selected source functions and exact source tree; no dynamic execution or full language proof. No historical Brain CLI results are imported as exporter results. Unknown/abstract witnesses remain review items; an analyzer's silence does not establish safety. QA tool modules are excluded from application coverage and independently tested.
