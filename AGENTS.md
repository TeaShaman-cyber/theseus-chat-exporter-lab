# Agent instructions

Read specs/export/core/spec.md and verify.md before changes. Issue-first for substantial work. Use native SpecD 0.2.0 from tools/specd, schema-std 0.1.1; compile context, create change, complete and validate artifacts, and use CLI lifecycle transitions before implementation. Do not fabricate lifecycle state. TDD, exact-head QA, no silent data loss, no guessed identity. CRAP is advisory. Preserve raw provenance; derived snapshots are not canonical history. No live account access or automated extraction without separate authorization and policy review. No real histories in Git or CI.

## Research objective

Issue #16 supersedes the exporter and alternative-client objectives. Investigate the official client's architecture, local evidence availability and limitations, using the least invasive reproducible method that answers the research question. Prefer public source; use read-only static analysis and disassembly of non-sensitive components where appropriate. Ordinary diagnostic observation is allowed; do not reconstruct private authorized protocols, bypass protections, collect credentials or automate account-history extraction. Do not equate static structure with runtime proof. Record negative and UNKNOWN results as valid outcomes. Existing adapters are historical evidence tools; do not promote them to a live acquisition pipeline.

**Goal continuity (#28):** The ordinary desktop ChatGPT client is the primary object. Each iteration identifies the architecture, supported user-history evidence, or telemetry question advanced, the evidence gap and the next unresolved question. Diagnostic collectors, QA, resource measurements and standalone Codex comparisons are subordinate methods; continue auxiliary work only for a demonstrated research need. Prefer supported upstream interfaces and improvements, including reproducible reports or patches for appropriate open-source components. A verified upstream resolution is success. See the core requirement "Desktop research goal continuity and upstream-first outcome"; existing authority boundaries and separate external-submission approval remain unchanged.

For candidate upstream defects, preserve version, environment, minimal reproduction, expected/actual results and sanitized evidence. Keep unverified causes explicit; external publication requires separate authorization. Raw proprietary packages and private conversation data stay outside Git and CI.

## Issues as the research journal

GitHub Issues are the durable research journal; chat is a working surface, not the sole record. Reuse the relevant Issue for each research iteration (create one first for a new research line under the Project Contract).

Before reporting an iteration as complete, record its research question, exact source/client and tool versions when relevant, method, observed results (including negative results and failed experiments), FACT / INFERENCE / HYPOTHESIS / UNKNOWN distinctions, limitations, verification evidence, and the next unresolved question or final disposition in that Issue. Link relevant commits, PRs and reproducible artifacts; keep private logs, conversation contents, secrets and proprietary raw data outside GitHub. Verify the journal write by readback and include the Issue or comment link in the user-facing result. If recording is blocked, state that explicitly; do not call the iteration complete. A chat summary or local-only artifact does not substitute for the Issue receipt. Do not close an ongoing research Issue merely because one experiment finished.

## Language architecture and QA scope

Go is primary for maintained recurring research instruments. Preserve Python research and reference implementations; use incremental synthetic differential tests before replacing a component. Python and SQL remain appropriate for exploratory analysis. A primary-language change or introduction of Rust as a maintained implementation language needs an explicit owner-approved architectural decision. Follow #23 for language-specific CRAP and Sonar scope; report exclusions and unknown evidence rather than treating a Go-only green report as whole-lab QA. No change to collection authority.
