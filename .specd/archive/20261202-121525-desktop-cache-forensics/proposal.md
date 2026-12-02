# Proposal: desktop-cache-forensics

## Motivation

Issue #3 seeks a lower-lag primary-message boundary for Session Search. The official Linux desktop client has now been observed to persist provider responses in Chromium's local HTTP cache, so the next step is to preserve a reproducible offline decoder rather than rely on manual inspection.

## Current behaviour

The accepted WSL inventory and semantic package projections describe installed code, but no versioned experiment can validate a saved Chromium cache entry, inspect IndexedDB metadata safely, or package a cached conversation response for the existing Session Search importer.

## Proposed solution

Add an isolated offline experiment for explicitly saved local desktop artifacts: a Chromium Simple Cache container parser with integrity checks, a metadata-only Chromium IndexedDB LevelDB parser, and a deterministic portable-artifact builder for one saved cached conversation response. Synthetic fixtures run in CI. Real profile/cache bytes never enter Git or CI.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: existing offline-source, evidence-identity and reproducibility requirements are preserved.
  - Depends on (added): none

## Impact

New files under `experiments/desktop-cache-forensics/` plus a synthetic-only CI job. No application/runtime code or production corpus changes.

## Technical context

Local WSL evidence on package 26.1123.92249 found: metadata-only ChatGPT catalog rows in codex.db; Chromium IndexedDB metadata for Statsig/Spaces only; and 10 large Brotli JSON conversation responses in the HTTP disk cache. All ten are local-cache observations and overlap the local ChatGPT catalog. A representative cached response and then all ten passed the pinned Session Search importer locally; nine are explicitly PARTIAL_SESSION_SLICE. The experiment must preserve cache bytes and hashes, reject identity mismatch/duplicate JSON/invalid integrity, and never perform a provider request or read a live profile implicitly.

## Open questions

Whether passive cache observations are sufficiently complete/current for operational corpus admission remains unresolved. Live watching, UI automation, provider requests and production ingestion are outside this change.
