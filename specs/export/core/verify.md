# Verification: Official ChatGPT client research core contract

## Requirements

### Requirement: Offline source boundary

#### Scenario: Synthetic artifact supplied

- **GIVEN** a synthetic local artifact
- **WHEN** offline processing runs
- **THEN** no provider access or production corpus write occurs

### Requirement: Evidence identity and incompleteness

#### Scenario: Repeated observation

- **GIVEN** two identical observations of one message
- **WHEN** observations are reconciled
- **THEN** the logical message is not duplicated

#### Scenario: Conflicting or missing evidence

- **GIVEN** conflicting observations or missing identity
- **WHEN** evidence is evaluated
- **THEN** uncertainty remains explicit and no authoritative complete history is asserted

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
- **THEN** it includes version, minimal reproduction, expected and actual results, and sanitized evidence
- **AND** unverified causes remain hypotheses and publication is a separate authorized action
