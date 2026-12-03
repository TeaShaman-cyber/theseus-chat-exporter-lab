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

### Requirement: Reproducible verification

#### Scenario: An analysis was not executed

- **GIVEN** a configured but unexecuted QA tool
- **WHEN** a receipt is produced
- **THEN** the result is not described as passing

### Requirement: Research evidence and upstream defects

#### Scenario: Inconclusive local observation

- **GIVEN** a version-pinned structural observation or diagnostic symptom
- **WHEN** runtime behavior or history completeness cannot be independently established
- **THEN** the report records the limitation and an UNKNOWN or negative finding without requiring exporter implementation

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
