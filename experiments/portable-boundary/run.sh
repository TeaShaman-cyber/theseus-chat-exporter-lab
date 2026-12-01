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
(cd "$here" && go run . "$tmp/artifact.zip" && go run . "$tmp/second.zip")
cd "$tmp"
cmp artifact.zip second.zip
export PYTHONDONTWRITEBYTECODE=1
python3 -m session_search.importer artifact.zip --db test.sqlite
python3 verify.py
