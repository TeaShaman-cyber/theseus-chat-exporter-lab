# Design: wsl-semantic-projection

## Non-goals

No user profile/history database, credentials, network capture, provider requests, runtime instrumentation, deobfuscation claim, or modification of installed software. Static route/marker occurrence is not proof of execution or storage.

## Affected areas

- `experiments/wsl-semantic/semantic.py`
- `experiments/wsl-semantic/test_semantic.py`
- `experiments/wsl-semantic/README.md`
- existing `experiments/wsl-inventory/requirements.lock`

## Approach

Read the two package-owned ASAR archives directly, validate their pickle/JSON envelope and per-entry integrity before parsing package manifests. Project ASAR entries, package dependency edges, ELF dynamic metadata, bounded conversation/search route literals, literal IndexedDB names and explicit research markers to DuckDB and Parquet. Use sorted canonical rows, bidirectional EXCEPT ALL parity, one DuckDB thread and 256 MiB memory. Write manifest last. Hash the extractor at start and reject the run if the source changes before completion.

Static JavaScript scanning is deliberately bounded: only quoted conversation/global-search routes, literal indexedDB.open names and a fixed reviewed marker set. It is not a JavaScript parser or complete dataflow model.

## Evidence and testing

Synthetic ASAR parse/integrity controls, dependency ordering, literal/non-literal controls, schema smoke and source-change rejection. Real WSL acceptance requires two independent complete runs on the same installed package version with byte-identical manifests and identical table hashes.

## Spec impact

No-op delta: core semantics unchanged.
