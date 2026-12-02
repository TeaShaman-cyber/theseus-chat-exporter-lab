# Design: desktop-cache-forensics

## Non-goals

No live profile discovery by the committed tool, no cookie/token/credential access, no provider request, no browser/UI automation, no cache watcher, no production Session Search write and no claim of account-history completeness.

## Affected areas

- `experiments/desktop-cache-forensics/simple_cache.py` — bounded Chromium Simple Cache entry parser.
- `experiments/desktop-cache-forensics/indexeddb_metadata.py` — metadata-only Chromium IndexedDB LevelDB log parser.
- `experiments/desktop-cache-forensics/cache_artifact.py` — explicit saved cache entry to deterministic portable ZIP.
- paired synthetic unit tests and a hash-pinned Brotli dependency.
- `.github/workflows/qa.yml` — synthetic fixture job only.

## Approach

Simple Cache parsing validates initial/final magic, body/metadata CRC32 and optional key SHA-256 before exposing streams. The artifact builder accepts one explicit saved cache entry, requires the ChatGPT conversation response route, JSON content type and Brotli encoding, uses bounded incremental decompression, strict UTF-8/JSON with duplicate-key rejection, verifies URL/payload conversation identity, preserves exact source bytes, and writes a new deterministic ZIP with the manifest last.

IndexedDB handling does not use a generic LevelDB reader against Chromium's idb_cmp1 database. It parses only LevelDB log WriteBatch metadata, verifies physical CRC32C and decodes documented database/object-store metadata keys. It does not decode object-store values.

## Evidence and testing

Synthetic tests cover corrupt cache CRC, invalid magic, deterministic ZIP bytes, identity mismatch, encoding mismatch, duplicate JSON names, no-overwrite, resource bounds, LevelDB CRC32C and metadata decoding. Local real-data receipts remain in issue #3 and on the workstation only. A local pinned Session Search importer at commit 33e0e119df77ac7bbd68ddd833e2d9053f0e794a accepted all ten observed cached conversations: 2618 message occurrences, zero duplicate occurrences, integrity ok; nine partial and one complete exposed slice. This is importer compatibility evidence, not corpus acceptance.

## Spec impact

No-op delta: existing application semantics remain unchanged.
