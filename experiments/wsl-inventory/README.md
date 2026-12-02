# WSL package inventory (issue #3)

Local package metadata observer, not a chat exporter. Its only source is
`dpkg-query -L chatgpt` and lstat metadata for those package-owned entries.
It does not read regular-file contents, follow symlinks for content, access
profiles, inspect account state, or contact the service.

## Reproduce locally in WSL

Ubuntu 24.04 amd64, Python 3.12.3, DuckDB 1.5.5.
Use a private working directory and a fresh output directory name:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r requirements.lock
.venv/bin/python -m unittest -v test_inventory
.venv/bin/python inventory.py snapshot-first
.venv/bin/python inventory.py snapshot-second
cmp snapshot-first/manifest.json snapshot-second/manifest.json
```

The wheel lock is intentionally platform-specific. A different architecture
or Python ABI needs a separately verified lock. Do not copy the installed
app or generated snapshots into Git or cloud CI.

## Evidence

WSL observation 2026-12-02, installed package 26.1123.92249:
3316 entries, including 2827 regular files, 488 directories, 1 symlink.
Two independent runs returned the same canonical table SHA-256:
`cec8e5860840b5b89f383d82a18c70429a495d29083b7063bbd2325eb241f6ec`.
Three fixture tests passed. Both DuckDB/Parquet directions checked with
EXCEPT ALL; database reopened read-only. Source SHA-256:
`2e1dfedd411780c33f76a5e746c7ff2329bc58bc7a7d65a6dd3fe2635dc28066`.
The lock wheel was separately downloaded and its hash verified in WSL.
See issue #3 for the preliminary aggregate observation and follow-up.

## Limits

Logical metadata equality is not byte identity of the installed package,
semantic equivalence, or a proof of runtime usage. Package version checks
are not an atomic filesystem snapshot. A failed extraction may leave a
partial output directory; only a complete, verified manifest is admissible.
DuckDB physical bytes need not be identical. No conversation coverage or
acquisition mechanism is established. This experiment's fixture QA is
separate from the Go application QA.
