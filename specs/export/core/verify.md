# Verification: Official ChatGPT client research core contract

## Requirements

### Requirement: Offline source boundary

#### Scenario: Synthetic artifact supplied

- **GIVEN** a synthetic local artifact
- **WHEN** offline processing runs
- **THEN** no provider access or production corpus write occurs

#### Scenario: Ordinary diagnostic observation

- **GIVEN** a public source, non-sensitive installed component or ordinary diagnostic observation
- **WHEN** research evaluates it
- **THEN** the method remains read-only and excludes private protocols, protection bypass, credentials, automated history extraction and production ingestion

### Requirement: Desktop research goal continuity and upstream-first outcome

#### Scenario: Green process without evidence

- **GIVEN** a pending desktop evidence question and a completed QA or journal task
- **WHEN** no new observation satisfies the current probe criterion
- **THEN** the primary research question remains unresolved; PASS is not reported
- **AND** discretionary infrastructure changes remain frozen

#### Scenario: Discriminating probe

- **GIVEN** an available supported source, a stated hypothesis and an observable acceptance criterion with negative control
- **WHEN** a reproducible read-only probe runs
- **THEN** PASS requires verified new evidence satisfying that criterion, and NEGATIVE requires a tested counterexample
- **AND** a probe result alone does not establish complete history, telemetry coverage or production readiness
- **AND** no new SpecD change artifact is required merely to record the read-only experiment

#### Scenario: Blocked primary probe

- **GIVEN** the required source, capability, artifact or authority is unavailable
- **WHEN** the current probe cannot run or be independently verified
- **THEN** it records BLOCKED and the exact missing prerequisite rather than claiming progress or switching to a neighboring task
- **AND** no alternative route may evade an access or safety restriction

#### Scenario: Supported upstream resolution

- **GIVEN** a reproducible gap in supported user-history access or diagnostic telemetry
- **WHEN** the research evaluates remedies
- **THEN** a verified supported upstream resolution is success
- **AND** candidate evidence and proposals respect the existing source and privacy boundary, and external submission remains separately authorized

### Requirement: Evidence identity and incompleteness

#### Scenario: Repeated observation

- **GIVEN** two identical observations of one message
- **WHEN** observations are reconciled
- **THEN** the logical message is not duplicated

#### Scenario: Conflicting or missing evidence

- **GIVEN** conflicting observations or missing identity
- **WHEN** evidence is evaluated
- **THEN** uncertainty remains explicit and no authoritative complete history is asserted

### Requirement: Bounded diagnostic projection

#### Scenario: Exact row limit and overflow

- **GIVEN** synthetic empty, exact-cap and over-cap diagnostic files with and without a final newline
- **WHEN** the bounded scan runs
- **THEN** only materialized rows count, exact-cap inputs succeed and over-cap inputs fail before publication

### Requirement: Private diagnostic output custody

#### Scenario: Private output and rollback

- **GIVEN** synthetic observations and private, shared, symlinked and invalid output destinations
- **WHEN** a snapshot or refresh is attempted
- **THEN** only permitted private destinations receive output and rejected destinations are unchanged
- **AND** verified refresh retains atomic replacement and the previous good database on failure

#### Scenario: Header grammar

- **GIVEN** synthetic valid and invalid diagnostic headers with varied separators
- **WHEN** classified
- **THEN** grammar and allowlisted metadata are unchanged and separator processing does not require backtracking

### Requirement: Reproducible verification

#### Scenario: An analysis was not executed

- **GIVEN** a configured but unexecuted QA tool
- **WHEN** a receipt is produced
- **THEN** the result is not described as passing

### Requirement: Research evidence and upstream defects

#### Scenario: Inconclusive local observation

- **GIVEN** a version-pinned structural observation or diagnostic symptom
- **WHEN** runtime behavior or history completeness cannot be independently established
- **THEN** the report records UNKNOWN or BLOCKED without claiming research success
- **AND** an experiment that actually rejects a predeclared hypothesis may instead report NEGATIVE

#### Scenario: Candidate upstream defect

- **GIVEN** a repeatable defect observed in the official client
- **WHEN** a report is prepared for upstream
- **THEN** it includes version, environment, minimal reproduction, expected and actual results, and sanitized evidence
- **AND** unverified causes remain hypotheses and publication is a separate authorized action

#### Scenario: Conclusive research observation

- **GIVEN** a reproducible architecture or evidence finding
- **WHEN** a conclusion is reported
- **THEN** the exact source/client version, method, reproducibility conditions, evidence limits and unresolved questions are recorded

### Requirement: Durable research journal

#### Scenario: Research iteration completion

- **GIVEN** a completed or inconclusive research experiment
- **WHEN** its receipt is recorded
- **THEN** the covering Issue contains the question, versions, method, observations, epistemic status, limitations, verification and disposition, and a readback confirms persistence
- **AND** failed readback prevents a completion claim

### Requirement: Passive observability research

#### Scenario: Synthetic passive measurement

- **GIVEN** synthetic diagnostic observations including missing events, duplicates and schema drift
- **WHEN** a candidate projection is evaluated
- **THEN** replay is deterministic, coverage and drift are explicit, missing observations are unknown, and client duration is not called server inference latency
- **AND** disallowed fields are excluded and no LLM inference calls are added

#### Scenario: Unsupported signal

- **GIVEN** a signal not exposed through supported observations
- **WHEN** its availability is evaluated
- **THEN** the result remains unknown without extending collection authority

### Requirement: Go-first language architecture

#### Scenario: Incremental migration

- **GIVEN** a recurring Python research instrument and a proposed Go replacement
- **WHEN** replacement is evaluated
- **THEN** Python remains available as reference until synthetic differential tests demonstrate equivalent accepted behavior and failure semantics
- **AND** a primary-language change or introduction of Rust requires an explicit owner-approved decision

### Requirement: Explicit polyglot QA scope

#### Scenario: Quality evidence census

- **GIVEN** Go core, separate Go modules, Python research code and excluded QA or generated artifacts
- **WHEN** QA reports are evaluated
- **THEN** scope and exclusions, exact revision, per-language complexity and coverage basis, measured and unknown counts and hotspots are explicit
- **AND** Sonar analyzed scope and actual quality gate are distinguished from local advisory CRAP and scan success

#### Scenario: Missing measurement

- **GIVEN** a function without matched coverage or an unavailable analysis
- **WHEN** a quality receipt is produced
- **THEN** it remains UNKNOWN rather than zero or passing

### Requirement: QA toolchain continuity

#### Scenario: Static correctness and reuse

- **GIVEN** tracked Python and a known reusable static lint profile
- **WHEN** fixture QA runs
- **THEN** the pinned lint checks the tracked Python and a nonzero result prevents acceptance
- **AND** the QA contour identifies adopted and pending tools, their scope, and generated artifact exclusions
