# Official desktop cache forensics — issue #3

Offline parsers for explicitly saved local artifacts from the official ChatGPT Linux desktop client. This experiment is deliberately passive: it does not discover the live profile, read credentials or cookies, automate the UI, make provider requests, watch cache directories, or write a production corpus.

Generated/private artifacts never belong in Git or public CI.

## Components

simple_cache.py validates the observed Chromium Simple Cache v5 _0 container: initial/final magic, body/metadata CRC32 and optional key SHA-256. It exposes the captured key, stream-1 body and stream-0 metadata only after integrity checks.

indexeddb_metadata.py is intentionally not a generic LevelDB reader. It reads a saved LevelDB log, verifies each physical-record CRC32C, applies WriteBatch put/delete operations and decodes only documented Chromium IndexedDB database/object-store metadata keys. Object-store values are not decoded.

cache_artifact.py accepts one explicitly supplied saved Simple Cache entry for the ChatGPT single-conversation response route. It requires JSON plus Brotli, performs bounded decompression and strict duplicate-key-rejecting JSON parsing, requires URL/payload identity equality, preserves the exact source cache bytes, and writes a deterministic portable ZIP with the manifest last.

The portable ZIP contains private conversation payload bytes and therefore must remain private. Its coverage is derived later by the pinned Session Search importer from page_info; the adapter itself makes no completeness claim.

## Synthetic QA

Ubuntu 24.04 / Python 3.12:

    python3 -m venv .venv
    .venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements.lock
    .venv/bin/python -m unittest -v test_indexeddb_metadata test_simple_cache test_cache_artifact

The lock is platform-specific for CPython 3.12 Linux amd64. A different Python ABI or architecture needs a separately verified wheel hash.

## Local acceptance checkpoint — 2026-12-02

On the user-owned WSL workstation, package chatgpt 26.1123.92249:

- a consistency-checked Chromium HTTP-cache snapshot contained 118 _0 entries totaling about 3.45 MB;
- 10 distinct full conversation-response cache entries were observed, all matching IDs already present in the 100-row local ChatGPT thread catalog;
- the responses were application/json with content-encoding br, and each used num_turns=10; nine reported has_previous_page=true;
- decoded structure contained 2,618 message objects. Without printing message text, aggregate payload inspection confirmed 1,525 messages with textual payload and about 1.48 million text characters;
- all ten locally generated private ZIPs passed Session Search importer commit 33e0e119df77ac7bbd68ddd833e2d9053f0e794a: 2,618/2,618 message occurrences, zero conflicting duplicate occurrences, SQLite integrity ok; coverage was 9 PARTIAL_SESSION_SLICE and 1 COMPLETE_EXPOSED_CONVERSATION; 1,207 messages were indexed;
- a later cache snapshot did not show conversation-body changes during the same live chat interval. Therefore this is evidence for an opportunistic already-fetched tail, not a proven journal of every streaming turn.

The observed Local Storage conversation-named key was traced statically to codex.chatgpt-conversations.device-id; it is a device-ID setting, not a transcript store. A CRC-verified metadata-only IndexedDB log snapshot exposed Statsig/Spaces databases and object-store names only; no transcript claim is made from that surface.

## Limits

A cache hit is evidence only for the exact captured response. Cache eviction, revalidation, request pagination and client behavior can create gaps. The current Simple Cache parser covers the observed inline v5 entry layout; it is not a general Chromium cache implementation. The IndexedDB parser covers metadata present in the saved log and does not reconstruct SSTables or prove absence from the full IndexedDB state.

cache_present != complete_history and importer_acceptance != corpus_admission.

Live watching, UI automation, provider requests and production ingestion remain outside this experiment.
