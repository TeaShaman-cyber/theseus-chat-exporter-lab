# Tasks: desktop-cache-forensics

## 1. Offline cache evidence

- [x] 1.1 Preserve tested Simple Cache and IndexedDB metadata parsers with synthetic corruption controls.
      experiments/desktop-cache-forensics/
      (Req: Offline source boundary)
- [x] 1.2 Preserve deterministic explicit cache-entry artifact builder with strict identity and resource bounds.
      experiments/desktop-cache-forensics/cache_artifact.py
      (Req: Evidence identity and incompleteness)
- [x] 1.3 Add synthetic-only CI and document real-data limitations/importer receipt without committing private artifacts.
      .github/workflows/qa.yml
      (Req: Reproducible verification)
