# Local WSL resource observer (#13)

An offline diagnostics experiment. The observer reads ordinary aggregate OS
memory counters and process names/RSS/PSS, without reading command lines,
environment variables, profiles, credentials, conversation data or network traffic.
No provider API is called.

## Reproduce in WSL

Use a private working directory and Python 3.12 on Linux amd64. The platform
wheel lock is maintained in the adjacent wsl-inventory experiment.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --only-binary=:all: --require-hashes -r ../wsl-inventory/requirements.lock
.venv/bin/python -m unittest -v test_telemetry
.venv/bin/python telemetry.py capture telemetry-first
.venv/bin/python telemetry.py replay telemetry-first/observation.json telemetry-replay
cmp telemetry-first/manifest.json telemetry-replay/manifest.json
```

Each output directory must be new. It holds a frozen aggregate observation,
two DuckDB relations (sample and process_groups), matching Parquet tables,
and a final manifest. Schema v2 records the capture source SHA-256 inside
the frozen observation and the replay publisher SHA-256 separately. Duplicate
JSON members are rejected. Version 1 observations remain unchanged; use the
original version 1 source (commit b547c5265df4a189f3669b18294931e5dd05e13a)
for replay of those observations. No provenance is inferred during migration.
The package version relates the observation to a
separate package inventory. No generated observations belong in Git.

## Verification

The exact extractor and test source passed four synthetic tests in the
local WSL environment after an initial RED run. Review follow-up adds three
fixtures (exact byte names, duplicate members, required capture identity) and
assertions about independent capture/publisher identities; all seven passed
in the hash-pinned QA environment. The existing CI fixture step now includes
the telemetry tests. A local capture and replay
produced identical logical SHA-256 and manifest bytes, with independent
read-only DB readback and bidirectional EXCEPT ALL parity. This tests the
projection of a fixed observation, not repeatability of a changing runtime.

## Limits

Process enumeration is not atomic; process names may be ambiguous or
processes may exit or be replaced during capture. Zero means no observed
matching names in the scan, not proof of global absence. Missing metrics
are NULL rather than zero; incomplete groups have no reported aggregate
total. RSS can double-count shared pages, so PSS is preferable when
available. No application history or acquisition channel is established.
