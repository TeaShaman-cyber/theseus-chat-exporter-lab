# WSL semantic package projection — issue #7

Deterministic, offline static projection of the installed ChatGPT Linux desktop
package. This follows the evidence discipline used in Local Lab firmware
warehouse and Brain CLI codegraph work: extraction first, interpretation later.

## Scope

The extractor reads only package-owned inputs:

- /usr/lib/chatgpt/resources/app.asar
- /usr/lib/chatgpt/resources/webview.asar
- regular files returned by dpkg-query -L chatgpt for ELF dynamic metadata

It validates ASAR file SHA256 integrity before parsing package manifests. It
does not read the user's profile, chat databases, credentials, browser storage,
network traffic, or live provider APIs. Static string occurrence is not proof
of execution, persistence, reachability, or API availability.

## Reproduce on the WSL workstation

Ubuntu 24.04 amd64, Python 3.12.3, DuckDB 1.5.5. Reuse the hash-pinned lock from
the accepted package-inventory experiment.

    python3 -m venv .venv
    .venv/bin/python -m pip install --only-binary=:all: --require-hashes -r ../wsl-inventory/requirements.lock
    .venv/bin/python -m unittest -v test_semantic
    .venv/bin/python semantic.py semantic-a
    .venv/bin/python semantic.py semantic-b
    cmp semantic-a/manifest.json semantic-b/manifest.json

The extractor hashes its own source before collection and again immediately
before the completion manifest. A mid-run source change rejects the snapshot.
The manifest is written last. DuckDB and every Parquet table are compared in
both directions with EXCEPT ALL.

## Accepted local observation: package 26.1123.92249

Stable extractor SHA256:
ec38a8da40e3840478b43b4acef1020c91035ca5a7dd3cc715af203cf4df2511.

Two independent complete runs produced byte-identical manifests (manifest SHA256 0c93ce7037fc6f8db03b614554c0bf68c9aeac7ee8e136fde68b3f8fac71acb7). Row counts:

| table | rows |
| --- | ---: |
| asar_archives | 2 |
| asar_entries | 15,781 |
| package_manifests | 57 |
| dependency_edges | 413 |
| elf_binaries | 32 |
| elf_needed | 189 |
| static_routes | 140 |
| indexeddb_names | 9 |
| static_markers | 139 |

Observed package facts include:

- root manifest openai-codex-electron version 26.1123.92249, product name Codex,
  entry point .vite/build/early-bootstrap.js;
- root runtime dependency on better-sqlite3;
- static application markers include codex.db, local_thread_catalog,
  local_thread_catalog_history_coverage and thread_timeline_ledger;
- bounded web/app literals include /conversations, /conversations/batch,
  /conversations/search and /global/search;
- literal IndexedDB names found by the bounded scan are Codex/library/spaces,
  upload carryover and WebRTC related; no ordinary Chat history database name
  was established by this scan.

These observations do not establish that ordinary Chat history is absent
locally, nor that any route is callable. They support only the next research
question: distinguish the local Codex/thread store from the Chat/Work history
surface without inspecting private user data.

Generated databases and Parquet snapshots stay local and are intentionally not
committed.

## Package identity follow-up

Issue #7 follow-up hardens long-run provenance with a package identity gate.
The candidate extractor SHA256 is
e74221db41b02ccdeffb0fae2ade66797079eff38be55a00f3509c2aa7f5a4f7.

It reads the installed version, hashes the dpkg declared md5sums control file
and builds a deterministic metadata fingerprint over the package path set
before and after collection. A mismatch rejects the snapshot before manifest.
Two WSL replays produced byte-identical manifests, preserved every prior nine
table hash, and recorded declared-md5sums SHA256
63b08e1b71d45bd0bac660ac1d94cd9e3dee118a1b2b62deb733711356bbae82.

The final accepted follow-up manifest also records package path metadata SHA256
bc9346daf84d98083ec3e02270f3821d06dfb0110d9714d35edfcf7a8bdb7358.
