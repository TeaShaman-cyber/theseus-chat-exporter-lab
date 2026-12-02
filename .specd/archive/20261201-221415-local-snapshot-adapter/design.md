# Design: local-snapshot-adapter

## Non-goals

No automated acquisition, account access, foreign credential handling, production writes, or inferred provider identity. Not a CoS or Bridge native-format parser.

## Affected areas

- `experiments/portable-boundary/main.go` — bounded strict local snapshot decoder and portable ZIP writer.
- `experiments/portable-boundary/main_test.go` — synthetic positive and negative controls.
- `experiments/portable-boundary/run.sh` — reproducible independent integration.
- `experiments/portable-boundary/README.md` — format and evidence limitations.
- `experiments/portable-boundary/mutate.py` — isolated single-site negative controls.
- `.github/workflows/qa.yml` — run experiment tests in existing Go evidence job.

## Approach

Read at most 8 MiB + one byte. Strict JSON v2 with required fields, unique keys, valid Unicode, roles user/assistant/unknown, consecutive indices starting at one. Reject ambiguity rather than infer identity. No input title or text rewriting. Use raw SHA256 as isolated snapshot namespace, preserve exact source bytes in the manifest and ZIP, always mark both edges unknown/partial. No output overwrite; propagate I/O errors and remove incomplete output. No automatic reconciliation across different snapshots.

## Evidence and testing

TDD negative malformed, duplicate keys, lone surrogate, missing or null fields, gaps, role, bound, and distinct repeated text; deterministic ZIP, raw hash, importer round-trip and tamper control. Report nested experiment QA separately from application QA.

## Spec impact

No-op delta: existing offline and identity requirements preserved.
