# Design: static-search-wiring

## Non-goals

No user profile/database inspection, no live API call, no message-body extraction, no claim of runtime reachability, and no claim that a static UI route is callable.

## Affected areas

- experiments/wsl-search/search_static.py — deterministic static extractor.
- experiments/wsl-search/test_search_static.py — synthetic fail-closed controls.
- experiments/wsl-search/README.md — real WSL acceptance and evidence limits.
- .github/workflows/qa.yml — clean fixture QA.

## Approach

Read only package-owned ASAR entries through the accepted integrity reader. Find the unique hostKind chatgpt catalog source, identify its mapper through the nearby map call, parse the mapper entry object and retain only top-level field names. Normalize the list, project-list, batch and project-lookup endpoint templates. Fail when the batch full-history flag is dynamic rather than silently infer it.

Separately project bounded exact search key prefixes and the exact UI search route literals conversations/search and global/search. Store five derived tables in DuckDB/Parquet, verify every table bidirectionally with EXCEPT ALL, reopen read-only, bind the extractor source and package identity, and write the manifest last.

## Evidence and testing

Synthetic tests cover mapper fields, endpoint normalization, dynamic full-history rejection, bounded key prefixes, exact UI routes, DuckDB/Parquet parity, no-overwrite and source-change rejection. Real WSL acceptance requires two byte-identical manifests for the same package identity.

## Spec impact

No-op delta: core semantics unchanged.
