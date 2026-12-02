# Proposal: static-schema-projection

## Motivation

Issue #7 has an accepted package-level semantic projection, but two remaining evidence gaps matter: a long run could cross an installed-package update, and manually queried SQLite schema evidence is not yet a reproducible projection.

## Current behaviour

The semantic extractor binds its own source and table hashes but only records the package version. Static schema findings were explored read-only in WSL but are not yet versioned as an extractor.

## Proposed solution

Add a package-identity stability gate to the semantic extractor and preserve a separate deterministic schema extractor that validates static CREATE TABLE statements with SQLite, identifies migration IDs, add-column helper calls and index relations, and publishes only derived identifiers/column metadata to local DuckDB/Parquet.

## Specs affected

### New specs

None.

### Modified specs

- default:export/core: existing offline/provenance requirements preserved.
  - Depends on (added): none

## Impact

Experimental package research only. No user database, profile/history rows, credentials, network traffic, live provider requests or production corpus writes.

## Technical context

The package identity gate combines installed version, the hash of dpkg's declared md5sums control file, and a deterministic metadata fingerprint over the package path set before and after the long projection. Two WSL replays confirmed stability. The schema projection uses Python sqlite3 only to validate package-owned static CREATE TABLE syntax; it stores table/column/index/migration identifiers and hashes, not raw application source.

## Open questions

Whether local catalog/timeline structures can safely support a future acquisition adapter remains unresolved and is outside this change.
