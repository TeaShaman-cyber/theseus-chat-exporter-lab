# Official ChatGPT client research core contract

## Purpose

Study the official ChatGPT client to understand its architecture, local data storage, and potential availability of conversation history independently of presentation. Evaluate relevance to Session Search as a research question, not an exporter deliverable. A secondary objective is reproducible evidence of defects for upstream reporting.

## Requirements

### Requirement: Offline source boundary

Offline evidence tools MUST consume only explicitly supplied local artifacts or synthetic fixtures. They MUST NOT contact a provider, obtain credentials, automate a web UI, or write a production corpus. Research MAY examine public source, non-sensitive installed package components and ordinary local diagnostic observations during normal client operation. It MUST NOT reconstruct private authorized protocols, bypass protections, collect credentials, or automatically extract account history. No exporter, replacement client or production synchronization is a deliverable.

### Requirement: Desktop research goal continuity and upstream-first outcome

GOAL.md MUST be read before procedural instructions. The primary research objective is to identify and verify a source of structured history and interaction-linked telemetry in the ordinary official desktop ChatGPT client independently of visual presentation, within the existing source boundary. Session Search is a history consumer; telemetry destinations remain undecided, and the observatory is an independent research context. A verified supported upstream resolution is success.

Maintain one current decision-oriented probe in GOAL.md. Before execution, state the specific hypothesis, available source, actual reproducible action or command, and observable acceptance and negative control. Do not invent executable commands for unavailable capabilities. A PASS requires new reproducible evidence satisfying the predeclared criterion; a NEGATIVE requires a discriminating experiment that rejects its hypothesis; BLOCKED records the specific unavailable capability, evidence or authority and stops the current probe. UNKNOWN, journal publication, green QA, and infrastructure output alone MUST NOT be counted as advancement of the research objective. A blocker MUST NOT trigger unrelated work or evasion of restrictions. A probe may close without solving the primary question; preserve that distinction.

Freeze discretionary infrastructure, including QA, Sonar, CRAP, CI, and tooling enhancements, until the active evidence question is resolved or the owner explicitly changes priorities. Repair only a demonstrated failure that blocks the current authorized probe or required acceptance checks; retain existing checks. Read-only research probes do not require new SpecD change artifacts; changes to code or normative contracts retain the existing change lifecycle and appropriate verification. Reuse existing findings and instruments rather than repeat archive counts, resource measurements, standalone Codex studies or donor implementations without a new discriminating hypothesis.

Prepare reproducible reports or supported interface proposals when justified; external submission remains separately authorized. No new access, acquisition, deployment, synchronization or publication authority follows from this requirement.

### Requirement: Evidence identity and incompleteness

Every accepted observation MUST carry a source identifier, conversation identifier and message identifier when known. Unknown identity or incomplete coverage MUST remain explicit and MUST NOT be promoted to authoritative complete history. Exact duplicate observations MUST NOT multiply logical messages; conflicting observations MUST NOT be silently overwritten.

### Requirement: Bounded diagnostic projection

A local diagnostic scan MUST accept up to 100000 materialized event rows, including empty lines terminated by a newline but excluding the nonexistent row after a final newline. It MUST reject larger projections without publishing a partial replacement.

### Requirement: Private diagnostic output custody

Local diagnostic output MUST be confined to an explicitly selected existing private operator-owned parent directory, without symlinked parent components or nonregular existing database destinations. New snapshot directories MUST NOT overwrite existing paths; refresh MUST preserve the last good regular database until a verified replacement is ready. Source files MUST remain untouched. Header parsing MUST use bounded non-backtracking separators with unchanged accepted grammar. The private parent is a trusted same-user workspace, not a sandbox against malicious processes of that user.

### Requirement: Reproducible verification

Changes MUST have requirement-linked verification. Go tests, race detector, vet, mutation witnesses and advisory CRAP reports MUST distinguish measured results from unknowns. Sonar analysis MUST NOT be claimed successful merely because configuration exists.

### Requirement: Research evidence and upstream defects

Every research conclusion MUST identify the exact client/source version, observation method, reproducibility conditions, evidence limits and unresolved questions. Prefer available public source; use read-only static analysis, including disassembly where appropriate, and deterministic local projections when justified by the research question. Static structure MUST NOT be treated as proof of runtime behavior or completeness. A discriminating negative result is valid evidence; UNKNOWN records a limitation, not research success. Defect reports MUST distinguish observed behavior from hypothesized cause, include expected and actual behavior and reproducible steps, and exclude private data and secrets. External submission requires separate authorization. Raw proprietary packages and private conversation data MUST remain outside Git and CI.

### Requirement: Durable research journal

Before claiming a research iteration complete, the agent MUST record its question, method, exact relevant versions, observed results including failures, epistemic status, limitations, verification evidence and next question or disposition in the covering GitHub Issue. The write MUST be independently read back. If unavailable, completion MUST remain blocked. Private data MUST NOT be included.

### Requirement: Passive observability research

Research MUST distinguish supported local diagnostics and ordinary user-visible observations from server-side inference and hypothesized causes. It MUST NOT generate additional LLM inference calls for passive measurements. A candidate local projection MUST use allowlisted metadata, explicit source/version and coverage, deterministic replay and explicit schema drift. Missing observations MUST remain unknown, not zero. Raw conversations, credentials, private URLs and tool payloads MUST NOT enter telemetry. External delivery, persistent deployment or client modification are not part of this research change.

### Requirement: Go-first language architecture

Go MUST be the primary implementation language for maintained recurring research instruments. Existing Python implementations MUST be preserved as research prototypes or differential references; Python and SQL remain suitable for statistical and exploratory research. Porting recurring components MUST proceed incrementally with synthetic differential evidence, including error, coverage, provenance and rollback semantics, before replacement. A primary-language change or introduction of Rust as a maintained implementation language MUST have an explicit owner-approved architectural decision based on measured needs. No bulk rewrite or new collection authority follows from this requirement.

### Requirement: Explicit polyglot QA scope

QA MUST enumerate project-owned implementation and research modules by language and role, including retained Python and separate Go modules, with explicit exclusions. CRAP MUST be reported per function with identified language, complexity and coverage basis, exact source revision and explicit UNKNOWN for unmatched coverage. CRAP remains advisory and MUST NOT combine incompatible coverage measures without labels. Sonar analysis MUST use project-specific source/test scope and available coverage imports, distinguish measured and excluded code, and report actual quality gate evidence separately from scan success. Existing Go graph risk overlays MUST remain intact; no Python graph coverage may be inferred from Go results.

### Requirement: QA toolchain continuity

The QA contour MUST record the applicable existing project-family tools, pinned versions, invocation scope, acceptance status and explicit exclusions or adoption debt. Tracked Python MUST pass a pinned static correctness lint before fixture acceptance. Prefer reusable static checks over bespoke tests for the same static property; preserve behavioral and mutation tests for runtime contracts. Generated or hash-bound artifacts MUST NOT be reformatted indiscriminately. New language or scope additions MUST update the QA census rather than silently bypassing the established contour.
