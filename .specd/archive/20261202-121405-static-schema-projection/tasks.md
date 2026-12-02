# Tasks: static-schema-projection

## 1. Package identity hardening

- [x] 1.1 Preserve and verify package-stability gate and tests.
      experiments/wsl-semantic/semantic.py
      (Req: Reproducible verification)

## 2. Static schema projection

- [x] 2.1 Preserve SQLite-validated static schema extractor and fixture tests.
      experiments/wsl-schema/schema_static.py
      (Req: Offline source boundary)
- [x] 2.2 Verify two independent WSL snapshots and logical parity.
      experiments/wsl-schema/README.md
      (Req: Reproducible verification)
- [x] 2.3 Document that static schema is candidate package evidence, not user-history authority.
      experiments/wsl-schema/README.md
      (Req: Evidence identity and incompleteness)
