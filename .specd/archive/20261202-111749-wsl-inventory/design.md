# Design: wsl-inventory

## Non-goals

No application content inspection, profile or history access, private API, credential handling, process arguments, or automated provider requests. No production corpus writes.

## Affected areas

- `experiments/wsl-inventory/inventory.py` — tested local package metadata extractor.
- `experiments/wsl-inventory/test_inventory.py` — local fixture tests.
- `experiments/wsl-inventory/requirements.lock` — exact wheel hash.
- `experiments/wsl-inventory/README.md` — replay and limits.
- `experiments/wsl-inventory/.gitignore` — generated data excluded.

## Approach

Preserve source byte-for-byte, pin the platform dependency, verify source digests, independently replay fixture tests. Package inventory remains local. Logical table equality rather than physical database equality.

## Evidence and testing

Three RED/GREEN tests, two actual WSL extractions with identical manifests, independent local DB readback, hash-verified wheel. Test separately from Go application QA. Output without a complete manifest is not accepted. The initial prototype checks package version before and after collection, not an atomic filesystem snapshot.

## Spec impact

No-op delta: unchanged core semantics.
