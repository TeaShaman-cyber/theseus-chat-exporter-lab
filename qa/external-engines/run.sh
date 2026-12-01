#!/usr/bin/env bash
set -euo pipefail
tool_dir="$(cd "$(dirname "$0")" && pwd)"
root="$(git -C "$tool_dir" rev-parse --show-toplevel)"
mode="${1:?codeql or goprove}"
base="${RUNNER_TEMP:?}/external-$mode"
out="$base/evidence"
mkdir -p "$out"
source_sha=$(git -C "$root" rev-parse HEAD)
test -z "$(git -C "$root" status --porcelain --untracked-files=all)"
git -C "$root" worktree add --detach "$base/source" "$source_sha"
trap 'git -C "$root" worktree remove "$base/source"' EXIT
test "$(git -C "$base/source" rev-parse HEAD)" = "$source_sha"
cp -r "$tool_dir/fixture" "$base/fixture"
{
 echo "source=$source_sha"
 echo "experiment=$(git -C "$root" rev-parse HEAD)"
 go version
 uname -sm
 free -m
 df -h "$base"
} > "$out/provenance.txt"
(cd "$base/fixture" && go test ./...) | tee "$out/fixture-tests.txt"
if [[ "$mode" == codeql ]]; then
 curl -fL --retry 2 -o "$base/bundle.tar.zst" https://github.com/github/codeql-action/releases/download/codeql-bundle-v2.27.6/codeql-bundle-linux64.tar.zst
 echo "ebdb5704296af9751b378a03b24fe1f7ede5727455905bb64a9a82939beb1b4b  $base/bundle.tar.zst" | sha256sum -c
 tar --zstd -xf "$base/bundle.tar.zst" -C "$base"
 rm "$base/bundle.tar.zst"
 q="$base/codeql/codeql"
 "$q" version --format=json > "$out/version.json"
 "$q" resolve qlpacks > "$out/packs.txt"
 for arm in fixture source; do
  /usr/bin/time -v -o "$out/$arm-create-time.txt" "$q" database create "$base/$arm-db" --language=go --source-root="$base/$arm" --command='go build ./...' --threads=2 --ram=6000
  for query in calls bounded discarded duration duration-flow; do
   /usr/bin/time -v -o "$out/$arm-$query-time.txt" "$q" query run "$tool_dir/queries/$query.ql" --database="$base/$arm-db" --search-path="$base/codeql/qlpacks" --output="$base/$arm-$query.bqrs" --threads=2 --ram=6000
   "$q" bqrs decode "$base/$arm-$query.bqrs" --format=csv --output="$out/$arm-$query.csv"
  done
 done
 /usr/bin/time -v -o "$out/default-time.txt" "$q" database analyze "$base/source-db" codeql/go-queries:codeql-suites/go-code-scanning.qls --format=sarifv2.1.0 --output="$out/default.sarif" --threads=2 --ram=6000
elif [[ "$mode" == goprove || "$mode" == goprove-compat ]]; then
 mkdir "$base/bin"
 if [[ "$mode" == goprove-compat ]]; then
  git clone --quiet --filter=blob:none --no-checkout https://github.com/ahmedaabouzied/goprove.git "$base/tool-source"
  git -C "$base/tool-source" checkout --quiet --detach 503c984e3e8f9bf75fd7bf6ebe6dca47ee68395b
  (cd "$base/tool-source" && go get golang.org/x/tools@v0.53.0 && go build -mod=readonly -o "$base/bin/goprove" ./cmd/goprove)
  git -C "$base/tool-source" diff -- go.mod go.sum >"$out/dependency.patch"
  git -C "$base/tool-source" rev-parse HEAD >"$out/tool-source.txt"
 else
  GOBIN="$base/bin" go install github.com/ahmedaabouzied/goprove/cmd/goprove@503c984e3e8f9bf75fd7bf6ebe6dca47ee68395b
 fi
 (cd "$tool_dir" && python3 -B -m unittest test_check_goprove)
 go version -m "$base/bin/goprove" > "$out/version.txt"
 for arm in fixture source; do
  set +e
  (cd "$base/$arm" && /usr/bin/time -v -o "$out/$arm-time.txt" timeout 180 "$base/bin/goprove" -no-color ./...) >"$out/$arm.txt" 2>&1
  rc=$?
  set -e
  echo "$rc" > "$out/$arm-exit.txt"
  cat "$out/$arm.txt"
  python3 -B "$tool_dir/check_goprove.py" "$arm" "$rc" "$out/$arm.txt"
 done
else exit 2
fi
