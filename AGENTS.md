# Agent instructions

Read specs/export/core/spec.md and verify.md before changes. Issue-first for substantial work. Use native SpecD 0.2.0 from tools/specd, schema-std 0.1.1; compile context, create change, complete and validate artifacts, and use CLI lifecycle transitions before implementation. Do not fabricate lifecycle state. TDD, exact-head QA, no silent data loss, no guessed identity. CRAP is advisory. Preserve raw provenance; derived snapshots are not canonical history. No live account access or automated extraction without separate authorization and policy review. No real histories in Git or CI.

## Research objective

Issue #16 supersedes the exporter and alternative-client objectives. Investigate the official client's architecture, local evidence availability and limitations, using the least invasive reproducible method that answers the research question. Prefer public source; use read-only static analysis and disassembly of non-sensitive components where appropriate. Ordinary diagnostic observation is allowed; do not reconstruct private authorized protocols, bypass protections, collect credentials or automate account-history extraction. Do not equate static structure with runtime proof. Record negative and UNKNOWN results as valid outcomes. Existing adapters are historical evidence tools; do not promote them to a live acquisition pipeline.

For candidate upstream defects, preserve version, environment, minimal reproduction, expected/actual results and sanitized evidence. Keep unverified causes explicit; external publication requires separate authorization. Raw proprietary packages and private conversation data stay outside Git and CI.
