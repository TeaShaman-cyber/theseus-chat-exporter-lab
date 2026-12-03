# Verification: Chat history exporter core contract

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
