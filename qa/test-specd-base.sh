#!/bin/sh
set -eu
out=$(mktemp)
trap 'rm -f "$out"' EXIT
if GITHUB_ACTIONS=true SPECD_DIFF_BASE= ./tools/dev/specd-check >"$out" 2>&1; then
  echo 'CI missing-base negative control accepted' >&2
  exit 1
fi
grep -q 'CI requires an explicit SpecD diff base SHA' "$out"
