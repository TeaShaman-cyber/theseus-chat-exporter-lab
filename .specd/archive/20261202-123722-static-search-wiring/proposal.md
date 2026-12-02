# Proposal: static-search-wiring

## Motivation

Issue #7 established deterministic package and SQLite-schema projections, but the boundary between ChatGPT cloud history metadata, local catalog state and multi-source search remained a manually inspected inference.

## Current behaviour

Accepted package evidence shows conversation/search routes and catalog markers, but it does not yet deterministically bind the ChatGPT catalog source to its endpoints, mapper fields and search namespaces.

## Proposed solution

Add a bounded static search-wiring projection that extracts the unique ChatGPT catalog source, its mapper output fields, normalized source endpoints, exact multi-source search key prefixes and exact UI search-route literals into local DuckDB/Parquet.

## Specs affected

### New specs

None.

### Modified specs

- default:export/core: existing offline/provenance requirements preserved.
  - Depends on (added): none

## Impact

Experimental static package research only. No user database/profile/history rows, credentials, live provider requests, runtime interception or production corpus writes.

## Technical context

The accepted static schema shows local_thread_catalog is metadata-oriented. Package code also contains a unique hostKind chatgpt catalog source, a batch request with include_full_history false, and a search worker with distinct ChatGPT, Codex local and Codex remote key namespaces. This change turns those observations into a fail-closed deterministic projection before further interpretation.

## Open questions

A supported full-message acquisition source remains unresolved and is outside this change.
