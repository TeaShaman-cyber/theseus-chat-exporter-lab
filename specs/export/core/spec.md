# Chat history exporter core contract

## Purpose

Provide a local, portable, provenance-bearing evidence boundary for later Session Search ingestion. The laboratory does not establish a new authoritative account acquisition route.

## Requirements

### Requirement: Offline source boundary

The initial implementation MUST consume only explicitly supplied local artifacts or synthetic fixtures. It MUST NOT contact a provider, obtain credentials, automate a web UI, or write a production corpus.

### Requirement: Evidence identity and incompleteness

Every accepted observation MUST carry a source identifier, conversation identifier and message identifier when known. Unknown identity or incomplete coverage MUST remain explicit and MUST NOT be promoted to authoritative complete history. Exact duplicate observations MUST NOT multiply logical messages; conflicting observations MUST NOT be silently overwritten.

### Requirement: Bounded diagnostic projection

A local diagnostic scan MUST accept up to 100000 materialized event rows, including empty lines terminated by a newline but excluding the nonexistent row after a final newline. It MUST reject larger projections without publishing a partial replacement.

### Requirement: Reproducible verification

Changes MUST have requirement-linked verification. Go tests, race detector, vet, mutation witnesses and advisory CRAP reports MUST distinguish measured results from unknowns. Sonar analysis MUST NOT be claimed successful merely because configuration exists.
