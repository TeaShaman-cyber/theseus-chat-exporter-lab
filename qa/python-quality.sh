#!/usr/bin/env bash
set -euo pipefail
root=$(git rev-parse --show-toplevel)
cd "$root"
interpreter=${1:?Python 3.12 QA interpreter}
# Preserve virtualenv selection rather than resolving its interpreter symlink.
python=$(cd "$(dirname "$interpreter")" && pwd)/$(basename "$interpreter")
out=$(realpath -m "${2:?new output directory}")
test ! -e "$out"
mkdir -p "$out"
export COVERAGE_FILE="$out/coverage-data"
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$root/experiments/wsl-semantic:$root/experiments/wsl-search"
# Reuse cookbook static correctness checks, not handwritten lint tests.
git ls-files -z '*.py' | xargs -0 -r "$python" -m ruff check --select E9,F63,F7,F82
"$python" -m unittest discover -s qa -p test_python_crap.py
for d in experiments/wsl-*; do
  test -d "$d"
  compgen -G "$d/test_*.py" >/dev/null
  (cd "$d"; "$python" -m coverage run --append --include='*/experiments/wsl-*/*.py' -m unittest discover -p 'test_*.py')
done
# Preserve diagnostic runtime checks under optimized Python as well.
(cd experiments/wsl-log-projection; "$python" -O -m unittest -v test_log_projection test_refresh_diagnostics)
"$python" -m coverage json --omit='*/test_*.py' -o "$out/coverage.json"
"$python" -m coverage xml --omit='*/test_*.py' -o "$out/coverage.xml"
"$python" qa/python_crap.py "$out/coverage.json" "$out/python-crap.csv"
git rev-parse HEAD > "$out/revision.txt"
"$python" -m pip freeze > "$out/tool-versions.txt"
