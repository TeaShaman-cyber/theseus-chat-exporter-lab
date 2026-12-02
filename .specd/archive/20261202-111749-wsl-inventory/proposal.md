# Proposal: wsl-inventory

## Motivation

Issue #3: preserve the tested local package-metadata inventory so it can be rebuilt after a workstation loss.

## Current behaviour

A local extractor and two matching metadata snapshots exist in WSL. Source and dependencies are not yet versioned.

## Proposed solution

Preserve tested source, requirement-linked checks and a hash-pinned dependency lock. Inventory is a derived diagnostic artifact, not an acquisition adapter.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: existing requirements preserved.
  - Depends on (added): none

## Impact

Experimental package metadata inventory isolated from the Go application and account data.

## Technical context

User requests deterministic local DuckDB/Parquet following Local Lab #359 and Brain CLI #8/#13. Use package-manager listed paths and filesystem metadata, verify equivalence, publish a manifest last, and compare independent replays.

## Open questions

Supported conversation acquisition remains unresolved and is outside this change.
