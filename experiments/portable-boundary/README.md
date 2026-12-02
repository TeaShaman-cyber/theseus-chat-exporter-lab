# Issue #3: acquisition boundary and portable integration witness

Goal: reduce Session Search acquisition lag without replacing real history with model summaries or requiring a new search system. The existing importer and downstream pipeline already exist; the missing boundary is obtaining fresh evidence. This witness does not solve live acquisition.

## Exact source comparison (2026-12-01)

| Source | Evidence | Limitation |
|---|---|---|
| Chat on Steroids, MIT, 6488f3d23b7e5f8f520f66ce062749f7bee2cabe | src/main/session/store.ts and src/shared/session.ts: events.jsonl for structured activity, atomically replaced messages/*.json shards keyed by kind and logical identity, origin/contentSeq, providerMessageId where observed, user parentId/replaces, streaming/final/retracted, overflow assets and meta.json. Local session can span multiple ChatGPT conversations. | Local capture, not complete account history; redacted and bounded text, missing assets and unreadable shards possible. Provider UUID and local message key are not equivalent; assistant conversation membership and branch lineage need evidence. |
| chatgpt-codex-bridge, MIT, 841e358395c187156cbf75d727c9c8cf3a34135a | packages/shared/src/types/payload.ts, asset.ts; apps/extension/src/content/extractors/extractMessages.ts; apps/bridge/src/writer/writeMarkdown.ts and writeManifest.ts: role, content, position, links, code blocks, assets with saved/unresolved/failed; persistent export is Markdown + manifests. | No stable provider message ID or per-message time in payload. Visible DOM order only, text normalization changes source, delimiter headings not escaped, export not reversible to raw graph. No complete history claim. |
| Session Search, 33e0e119df77ac7bbd68ddd833e2d9053f0e794a | docs/capture-adapter-contract.md, session_search/artifact.py, chatgpt_export.py, importer.py and speed_booster_export.py: source digest, portable manifest, stable artifact boundary, partial coverage, occurrence provenance, official branch graph, conflict rejection. | Importer compatibility alone is not corpus acceptance or live source availability. |

Source URLs:
- https://github.com/totec448-spec/chat-on-steroids/tree/6488f3d23b7e5f8f520f66ce062749f7bee2cabe
- https://github.com/afan914/chatgpt-codex-bridge/tree/841e358395c187156cbf75d727c9c8cf3a34135a
- https://github.com/TeaShaman-cyber/theseus-session-search-lab/blob/33e0e119df77ac7bbd68ddd833e2d9053f0e794a/docs/capture-adapter-contract.md

## Reproduction

Run ./experiments/portable-boundary/run.sh from the repository. Requires Go 1.27.3, Python 3 and gh access to the pinned Session Search source. Only synthetic data; source code retrieval is the sole external request. The script creates and deletes its own temporary directory. Do not pass real archives or connect to a production corpus.

Observed on exe.dev: two identical ZIPs, sha256 59a32a062fc5558b99564dba89e980ca8748bcd8cbf1ea04f28adfd9ff11b8a9; raw fixture SHA256 9c47bf581de5fdd53aacbc30c1de43a3d188410751072588e9f60764e47da0e7. Actual pinned Session Search importer returned PARTIAL_SESSION_SLICE, 3 messages, 3 indexed, 0 duplicates, SQLite integrity ok. Distinct repeated content retained; no provider IDs/times invented; tampered raw member rejected.

## Acquisition decisions and open boundary

- Official account export remains stronger provider graph evidence, but is delayed. Official documentation allows up to seven days: https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data.
- Current terms restrict programmatic extraction: https://openai.com/policies/terms-of-use/. No conclusion that a third-party extension is a permitted channel. Do not install/run either reference on the account.
- Follow Session Search #251: investigate documented first-party local-history surfaces independently of Codex thread history. No supported ordinary Chat account incremental enumeration interface has been established.
- The intended future acquisition contract is changed-conversation identity, immutable raw evidence and provenance, explicit incomplete coverage, overlap/reconciliation, then existing verified inbox/ingest/generation. Do not advance source checkpoints on delivery alone.
- For already supplied local snapshots, CoS's shard/revision model is the stronger design reference. Bridge-style positional evidence stays in isolated snapshot namespaces. Never infer provider IDs from text/position or label an unobserved branch as absent.
- This program hardcodes a synthetic fixture; it is not a real-data adapter, collector, robust ZIP validator or new corpus admission contract. Before any real-data adapter: strict UTF-8/JSON, duplicate keys and surrogate handling, bounded input, revision/conflict/gap semantics, safe assets, provenance verification, acceptance/reconciliation tests. No account access, no private data, no production ingestion.

## Local snapshot adapter (second experiment)

The adapter accepts **manually prepared, explicitly supplied** local JSON; it does not read a live account, automate UI, or parse native CoS/Bridge files. The wire format is intentionally narrow:

```json
{"title":"Local snapshot","messages":[{"index":1,"role":"user","content":"Example"},{"index":2,"role":"assistant","content":"Reply"}]}
```

From this directory run `go run . INPUT.json OUTPUT.zip` (Go 1.27.3). Output must not exist; the tool writes a private new file, not a crash-atomic transaction. Use a user-controlled private output directory. Input is bounded to 8 MiB. JSON keys, Unicode, types, field presence, roles and consecutive indices are checked; unknown fields fail closed. Empty text and exact whitespace are retained. The source bytes and their SHA256 are preserved. Identical bytes produce identical archives, but different snapshots have isolated identities: do not infer cross-snapshot reconciliation, branch relationships, timestamps, attachment completeness or provider identity. Never send local real-history output to GitHub/CI.

The independent synthetic integration uses the same pinned Session Search importer as the first witness. Three ordinary dialogue occurrences produce three FTS rows; in a second edge fixture, three stored occurrences (unknown role, empty text, whitespace) produce two FTS rows. This distinguishes preservation from search indexing. Tampering fails. New fixture ZIP SHA256: 58e883299b2f91deaebb1967ccdc29c84675ddc6608f0ebdce07ed0854c010ea; input SHA unchanged. Local Go tests/race/vet, 87.0% statement coverage, 8/8 curated mutants killed and a 5s fuzz run (88,303 executions). Advisory CRAP maximum 10 (decode, 100% statement coverage); main 0% coverage, CRAP 6. These are nested experiment results, not production module results. No abstract whole-module proof claimed.

Reproduce with `./run.sh` and `python3 mutate.py`. Native CoS shard/revision adapter, attachment custody, crash-atomic output, full corpus acceptance/reconciliation, and a permissible acquisition channel are still open. The old hardcoded-fixture receipt above is historical.
