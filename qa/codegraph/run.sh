#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
tool="$(cd "$(dirname "$0")" && pwd)"
root="$(git -C "$tool" rev-parse --show-toplevel)"
out="$(realpath -m "${1:?new output directory outside repository}")"
case "$out/" in "$root/"*) echo 'output must be outside source checkout' >&2; exit 2;; esac
test ! -e "$out"
test -z "$(git -C "$root" status --porcelain --untracked-files=all)"
mkdir "$out"
{
  printf 'source_commit='; git -C "$root" rev-parse HEAD
  printf 'source_tree='; git -C "$root" rev-parse HEAD^{tree}
  go version
  duckdb --version
  go env GOOS GOARCH
  (cd "$tool/.." && "$HOME/.elan/bin/lean" --version)
} > "$out/provenance.txt"
(cd "$tool" && go test -mod=readonly ./... && python3 -B -m unittest discover -p 'test_*.py') 2>&1 | tee "$out/analyzer-tests.log"
(cd "$tool" && CODEGRAPH_FULL_DEPS=0 go run -mod=readonly . "$root" "$out")
(cd "$root" && go test -race -coverpkg=./... -coverprofile="$out/coverage.out" ./... && python3 qa/crap.py "$out/coverage.out" "$out/crap.csv") | tee "$out/coverage.log"
sql() { (cd "$out" && duckdb -bail codegraph.duckdb < "$tool/$1.sql") > "$out/$1-report.txt"; }
sql analyze
sql whole
python3 -B "$tool/whole_verify.py" "$out/codegraph.duckdb" "$out/verification"
python3 -B "$tool/lean_graph_verify.py" "$out/verification"
python3 -B "$tool/algorithms.py" "$out/verification" "$out/algorithms"
python3 -B "$tool/effects.py" "$out/codegraph.duckdb" "$out/effects"
for f in algorithms effects sonar_rules obligations error_flow; do sql "$f"; done
(cd "$tool/.." && for f in EffectFixpoint SignedBounds LoopBounds; do "$HOME/.elan/bin/lean" "$f.lean"; done) | tee "$out/lean-models.txt"
! grep -q sorryAx "$out/lean-models.txt"
(cd "$tool" && CODEGRAPH_FULL_DEPS=1 GOMEMLIMIT=1300MiB timeout 120s go run -mod=readonly . "$root" "$out/dependency-dispatch")
for f in functions.csv calls.csv instructions.csv defuse.csv provenance_nodes.csv provenance_edges.csv provenance_operands.csv memory_events.csv limit_arithmetic.csv numeric_projection.jsonl field_projection.jsonl; do cmp "$out/$f" "$out/dependency-dispatch/$f"; done
sql value_flow
python3 -B "$tool/value_verify.py" "$out/codegraph.duckdb" "$out/value-verification"
python3 -B "$tool/lean_graph_verify.py" "$out/value-verification" --single
sql provenance
python3 -B "$tool/provenance_verify.py" "$out/codegraph.duckdb" | tee "$out/provenance-verify.json"
python3 -B "$tool/matched.py" "$out" "$out/matched"
sql matched
python3 -B "$tool/reaching.py" "$out" "$out/reaching"
sql reaching
python3 -B "$tool/matched.py" "$out" "$out/matched-memory" --extra-edges "$out/reaching/edges.csv"
sql limit_arithmetic
python3 -B "$tool/numeric_report.py" "$out" "$out/numeric-report"
# Negative graph endpoint control, isolated from the accepted evidence database.
cp "$out/codegraph.duckdb" "$out/negative.duckdb"
duckdb -bail "$out/negative.duckdb" -c "UPDATE calls SET callee='nonexistent-negative-control' WHERE resolution='static_local';"
if duckdb -bail "$out/negative.duckdb" -c "SELECT CASE WHEN count(*)=0 THEN 'PASS' ELSE error('missing static local target') END FROM calls c LEFT JOIN functions f ON c.callee=f.id WHERE c.resolution='static_local' AND f.id IS NULL" > "$out/negative-control.log" 2>&1; then
  # A future source with no local calls has no applicable subject.
  test "$(duckdb -csv -noheader "$out/codegraph.duckdb" -c "SELECT count(*) FROM calls WHERE resolution='static_local'")" = 0
  echo 'NO_APPLICABLE_LOCAL_CALLS' >> "$out/negative-control.log"
else
  grep -q 'missing static local target' "$out/negative-control.log"
fi
rm "$out/negative.duckdb"
(cd "$out" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
