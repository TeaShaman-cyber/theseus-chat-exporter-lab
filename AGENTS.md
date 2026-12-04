Read [GOAL.md](GOAL.md) before all other repository instructions.

# Agent instructions

## Research first

Work on the one current probe in GOAL.md. Before executing, identify its hypothesis, permitted source, actual reproducible action or command, observable acceptance and negative control. Do not invent commands for unavailable capabilities. PASS requires new verified evidence; NEGATIVE requires a discriminating experiment; BLOCKED records the missing prerequisite and stops the probe. UNKNOWN, a journal write, a green CI run or infrastructure output alone is not research progress.

Freeze discretionary QA, Sonar, CRAP, CI and tooling changes. Repair only a demonstrated failure blocking the current authorized probe or required acceptance checks. Keep existing checks intact. No repeated archive counts, resource measurements, standalone Codex comparisons or RESONEO implementation work without a new discriminating hypothesis. RESONEO is a knowledge donor only.

The primary object is the ordinary official desktop client. Session Search consumes history; telemetry destinations remain undecided; Public Observatory supplies independent context. Prefer supported upstream sources. A verified upstream resolution is success. See the core requirement "Desktop research goal continuity and upstream-first outcome".

## Boundaries

Prefer public source and read-only static analysis of non-sensitive components; ordinary local diagnostic observation is allowed. Do not reconstruct private authorized protocols, bypass protections, collect credentials or automate account-history extraction. Offline tools consume explicitly supplied local artifacts or synthetic fixtures. Preserve raw provenance, no silent data loss and no guessed identity. Do not equate static structure with runtime proof or derived snapshots with canonical history. No live account access or automated extraction without separate authorization and policy review; no new authority arises from this change. Raw proprietary packages, real histories, credentials and private logs stay outside Git and CI. Existing adapters are historical evidence tools, not an authorized live acquisition pipeline.

For candidate upstream defects, preserve version, environment, minimal reproduction, expected/actual results and sanitized evidence. Keep unverified causes explicit; external publication requires separate authorization.

## Change and verification discipline

Read specs/export/core/spec.md and verify.md before changes. Issue-first for substantial work. Ordinary read-only probes do not require new SpecD artifacts. Changes to implementation or normative contracts use native SpecD 0.2.0 from tools/specd, schema-std 0.1.1: compile context, create change, complete and validate artifacts, and use CLI lifecycle transitions before implementation. Do not fabricate lifecycle state. TDD for behavioral changes, exact-head required QA, CRAP advisory. Existing acceptance checks are not weakened.

## Issues as the research journal

GitHub Issues are the durable research journal. Reuse the relevant Issue; create one first for a new research line under the Project Contract. Record the hypothesis, criterion, exact source/client and tool versions when relevant, reproducible action, observations including failures, FACT / INFERENCE / HYPOTHESIS / UNKNOWN distinctions, limitations, independent verification and disposition. Link reproducible artifacts without private data. Verify the journal write by readback. A journal receipt does not prove research progress; failed readback blocks completion reporting. Do not close an ongoing research Issue merely because a probe finished.

## Language architecture and QA scope

Go is primary for maintained recurring research instruments. Preserve Python research and reference implementations; use incremental synthetic differential tests before replacing a component. Python and SQL remain appropriate for exploratory analysis. A primary-language change or introduction of Rust as a maintained implementation language needs an explicit owner-approved architectural decision. Follow #23 for language-specific CRAP and Sonar scope; report exclusions and unknown evidence rather than treating a Go-only green report as whole-lab QA. No change to collection authority.
