# Proposal: wsl-semantic-projection

## Motivation

Issue #7 extends the accepted WSL package inventory into a deterministic static structure projection of the installed ChatGPT Linux desktop package.

## Current behaviour

PR #6 preserves only package-manager path metadata. Local research has reproducible ASAR/package-manifest/ELF observations, but the semantic extractor is not yet versioned.

## Proposed solution

Preserve the tested offline extractor for ASAR structure, package dependencies, ELF dynamic metadata and bounded static JavaScript literal evidence. Generated DuckDB/Parquet remain local.

## Specs affected

### New specs

None.

### Modified specs

- `default:export/core`: existing offline/provenance requirements preserved.
  - Depends on (added): none

## Impact

Experimental static package research only. No account/profile/history reads, live provider requests, production corpus writes, or application modification.

## Technical context

Follow Local Lab #359/#361 and Brain CLI #8/#13: extraction precedes LLM interpretation; derived graph edges are candidate evidence, not runtime reachability. ASAR headers include per-file SHA256 integrity metadata. A discovered provenance race showed that a long-running extractor can change while a snapshot is produced, so the extractor now verifies its own source hash did not change before writing the completion manifest.

## Open questions

Whether any supported local state can later serve Session Search acquisition remains unresolved and is outside this change.
