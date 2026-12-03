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

## Toolchain continuity (#23)

| Tool/practice | Scope and status | Donor or next action |
|---|---|---|
| Ruff 0.15.22 | Pinned correctness subset E9,F63,F7,F82 on all tracked Python, before Python fixture QA | nakama-test version; marcopolo-cookbook profile |
| Ruff default lint/format | Baseline: 512 findings, 59 files would reformat; not a clean gate yet | Bounded cleanup, avoid wholesale donor changes |
| Python typing | No mypy/pyright/ty gate verified | Choose and baseline a maintained subset |
| Python mutation/property | Not adopted | 1f916-client mutmut 3.8.0, Hypothesis 6.168.0, cookbook reusable workflows; adapt pins to Python 3.12 |
| Go mutation/fuzz | 13 core and 8 portable curated mutants killed; two native fuzz targets | Existing CI, not exhaustive mutation score |
| CRAP and Sonar | Go core plus five WSL Python modules; exact-revision Python coverage import | Separate portable Go module now has independent CRAP/coverage artifact; Sonar import and pending diagnostic branch still need integration |
| Biome / JSON | No JS/TS tracked; 17 JSON files at baseline mostly generated SpecD and package locks; no Biome gate | Dreaming Worker / Session Search; classify authored JSON before linting, never blindly format hashed artifacts |
| JSON runtime conformance | Strict Go fixtures exist, independent corpus not yet integrated | Dreaming Worker pinned JSONTestSuite at 1ef36fa01286573e846ac449e8683f8833c5b26a; apply explicit parser policy |
| Shell static checks | Shellcheck/shfmt not verified as CI gates | Cookbook dev check; adopt with shell scope census |

Evidence and donor revisions: #23 comment 7388655906. Do not equate absence of findings in one scope with whole-repository quality. Keep language-specific reports separate. Static checks do not replace behavioral tests. No raw client artifacts in QA.

Portable Go QA (#23): the same pinned `qa/crap.py` accepts explicit source roots (defaults unchanged for core graph consumer). CI runs the existing offline module race tests with coverage and publishes `portable-go-quality-<revision>` with module, revision and metric basis. Blank coverage/CRAP is UNKNOWN, not zero. Portable Go report is distinct from core graph evidence; Sonar import for this module is still pending. No new runtime or collection capability.
Security acceptance: inspect Codex findings, Sonar Quality Gate and GHAS code-scanning alerts independently, including the default branch and the exact PR head ref. A successful scanner job is not evidence that the alert list is empty. Record outstanding alerts and their scope; do not suppress or dismiss findings merely to make CI green. At the #20 reconciliation baseline, GHAS main had five open Sonar alerts (1–5); PR head had four (6–9). These are separate scopes, not nine independent demonstrated vulnerabilities.
