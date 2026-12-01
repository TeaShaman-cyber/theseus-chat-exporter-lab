#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
root="$(git -C "$here" rev-parse --show-toplevel)"
out="${RUNNER_TEMP:?}/gobra-evidence"
mkdir -p "$out/generated" "$out/logs"
image=ghcr.io/viperproject/gobra@sha256:5e96431b06c2e6209aa767df9153bb4cf8b2620598598f1d7d3f3a74c09c14f9
printf '%s\n' "$image" > "$out/image.txt"
git -C "$root" rev-parse HEAD > "$out/experiment.txt"
report="${1:?numeric report from exact-head graph artifact}"
python3 - "$report" "$out" <<'EOF_PY'
import json,sys
from pathlib import Path
report=json.loads(Path(sys.argv[1]).read_text())
certs=[c for cs in report["unit_certificates"].values() for c in cs]
Path(sys.argv[2],"certificates.jsonl").write_text("".join(json.dumps(c)+"\n" for c in certs))
EOF_PY
sha256sum "$report" "$out/certificates.jsonl" > "$out/certificate-input.sha256"
(cd "$here" && python3 -B -m unittest discover -p "test_*.py") 2>&1 | tee "$out/generator-tests.txt"
python3 -B "$here/generate.py" "$out/certificates.jsonl" "$out/generated"
cp "$here"/fixtures/*.gobra "$out/generated/"
docker pull "$image"
docker image inspect "$image" >"$out/image-inspect.json"
docker run --rm --network none "$image" --help >"$out/help.txt" 2>&1
grep -q -- '--overflow' "$out/help.txt"
arms=(loops invalid-invariant overflow invalid-post)
if test -s "$out/certificates.jsonl"; then arms+=(obligations); else
  echo 'NO_APPLICABLE_UNIT_CERTIFICATES' > "$out/obligations-status.txt"
fi
for arm in "${arms[@]}"; do
  set +e
  /usr/bin/time -v -o "$out/logs/$arm.time" timeout 180 docker run --rm --network none --memory 6g --cpus 2 -v "$out/generated:/input:ro" "$image" --overflow -i "/input/$arm.gobra" >"$out/logs/$arm.txt" 2>&1
  rc=$?
  set -e
  echo "$rc" >"$out/logs/$arm.exit"
  tail -20 "$out/logs/$arm.txt"
done
python3 -B "$here/verify.py" "$out"
