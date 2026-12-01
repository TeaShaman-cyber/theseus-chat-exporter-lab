#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/session_search"
ss=33e0e119df77ac7bbd68ddd833e2d9053f0e794a
for f in artifact.py importer.py; do
  gh api "repos/TeaShaman-cyber/theseus-session-search-lab/contents/session_search/$f?ref=$ss" --jq .content | base64 -d > "$tmp/session_search/$f"
done
cp "$here/verify.py" "$tmp/verify.py"
printf '%s' '{"title":"synthetic local capture","messages":[{"index":1,"role":"user","content":"same text"},{"index":2,"role":"assistant","content":"answer"},{"index":3,"role":"user","content":"same text"}]}' > "$tmp/input.json"
(cd "$here" && go test -race ./... && go vet ./... && go run . "$tmp/input.json" "$tmp/artifact.zip" && go run . "$tmp/input.json" "$tmp/second.zip")
sha256sum "$tmp/artifact.zip" "$tmp/input.json"
cd "$tmp"
cmp artifact.zip second.zip
export PYTHONDONTWRITEBYTECODE=1
python3 -m session_search.importer artifact.zip --db test.sqlite
python3 verify.py
printf '%s' '{"title":"synthetic edge cases","messages":[{"index":1,"role":"unknown","content":"unattributed"},{"index":2,"role":"user","content":""},{"index":3,"role":"assistant","content":"  spaced  "}]}' > "$tmp/edge.json"
(cd "$here" && go run . "$tmp/edge.json" "$tmp/edge.zip")
python3 -m session_search.importer edge.zip --db edge.sqlite
python3 - <<'PY'
from pathlib import Path
from session_search.artifact import normalize_artifact
import sqlite3
a = normalize_artifact(Path("edge.zip"))
assert [(m.role, m.text, m.message_id) for m in a.messages] == [
    ("unknown", "unattributed", None), ("user", "", None), ("assistant", "  spaced  ", None)]
with sqlite3.connect("edge.sqlite") as db:
    assert db.execute("select count(*) from messages").fetchone()[0] == 3
    assert db.execute("select count(*) from messages_fts").fetchone()[0] == 2
print("PASS: unknown role, empty text, exact whitespace preserved; custody and indexing distinct")
PY
