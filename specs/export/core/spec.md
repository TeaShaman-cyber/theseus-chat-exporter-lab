# Official ChatGPT client research core contract

## Purpose

Study the official ChatGPT client to understand its architecture, local data storage, and potential availability of conversation history independently of presentation. Evaluate relevance to Session Search as a research question, not an exporter deliverable. A secondary objective is reproducible evidence of defects for upstream reporting.

## Requirements

### Requirement: Offline source boundary

Offline evidence tools MUST consume only explicitly supplied local artifacts or synthetic fixtures. They MUST NOT contact a provider, obtain credentials, automate a web UI, or write a production corpus. Research MAY examine public source, non-sensitive installed package components and ordinary local diagnostic observations during normal client operation. It MUST NOT reconstruct private authorized protocols, bypass protections, collect credentials, or automatically extract account history. No exporter, replacement client or production synchronization is a deliverable.

### Requirement: Evidence identity and incompleteness

Every accepted observation MUST carry a source identifier, conversation identifier and message identifier when known. Unknown identity or incomplete coverage MUST remain explicit and MUST NOT be promoted to authoritative complete history. Exact duplicate observations MUST NOT multiply logical messages; conflicting observations MUST NOT be silently overwritten.

### Requirement: Bounded diagnostic projection

A local diagnostic scan MUST accept up to 100000 materialized event rows, including empty lines terminated by a newline but excluding the nonexistent row after a final newline. It MUST reject larger projections without publishing a partial replacement.

### Requirement: Reproducible verification

Changes MUST have requirement-linked verification. Go tests, race detector, vet, mutation witnesses and advisory CRAP reports MUST distinguish measured results from unknowns. Sonar analysis MUST NOT be claimed successful merely because configuration exists.

### Requirement: Research evidence and upstream defects

Every research conclusion MUST identify the exact client/source version, observation method, reproducibility conditions, evidence limits and unresolved questions. Prefer available public source; use read-only static analysis, including disassembly where appropriate, and deterministic local projections when justified by the research question. Static structure MUST NOT be treated as proof of runtime behavior or completeness. Negative and UNKNOWN findings are valid research outcomes. Defect reports MUST distinguish observed behavior from hypothesized cause, include expected and actual behavior and reproducible steps, and exclude private data and secrets. External submission requires separate authorization. Raw proprietary packages and private conversation data MUST remain outside Git and CI.

### Requirement: Durable research journal

Before claiming a research iteration complete, the agent MUST record its question, method, exact relevant versions, observed results including failures, epistemic status, limitations, verification evidence and next question or disposition in the covering GitHub Issue. The write MUST be independently read back. If unavailable, completion MUST remain blocked. Private data MUST NOT be included.

### Requirement: Passive observability research

Research MUST distinguish supported local diagnostics and ordinary user-visible observations from server-side inference and hypothesized causes. It MUST NOT generate additional LLM inference calls for passive measurements. A candidate local projection MUST use allowlisted metadata, explicit source/version and coverage, deterministic replay and explicit schema drift. Missing observations MUST remain unknown, not zero. Raw conversations, credentials, private URLs and tool payloads MUST NOT enter telemetry. External delivery, persistent deployment or client modification are not part of this research change.
