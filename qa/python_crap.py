"""Advisory Python CRAP from Radon complexity and coverage.py statement lines."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

from radon.complexity import add_inner_blocks, cc_visit
from radon.visitors import Function


def function_rows(path, source, regions):
    blocks = {(b.lineno, b.name, b.classname): b for b in add_inner_blocks(cc_visit(source)) if isinstance(b, Function)}
    rows = []
    for block in blocks.values():
        matches = [(name, region) for name, region in regions.items() if region.get('start_line') == block.lineno]
        coverage = None
        if len(matches) == 1:
            name, region = matches[0]
            summary = region.get('summary', {})
            total, covered = summary.get('num_statements'), summary.get('covered_lines')
            if name.rsplit('.', 1)[-1] == block.name.rsplit('.', 1)[-1] and isinstance(total, int) and isinstance(covered, int) and 0 <= covered <= total and total > 0:
                coverage = covered / total
        cc = block.complexity
        rows.append(dict(path=path, line=block.lineno, function='.'.join(filter(None, (block.classname, block.name))), language='python', complexity=cc, coverage_basis='coverage.py statement lines', coverage=coverage, crap=None if coverage is None else cc + cc**2 * (1-coverage)**3, status='UNKNOWN' if coverage is None else 'MEASURED'))
    return sorted(rows, key=lambda row: (row['line'], row['function']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('coverage_json', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    files = json.loads(args.coverage_json.read_text())['files']
    tracked = subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')
    paths = sorted(p for p in tracked if Path(p).match('experiments/wsl-*/*.py') and not Path(p).name.startswith('test_'))
    rows = [row for p in paths for row in function_rows(p, Path(p).read_text(), files.get(p, {}).get('functions', {}))]
    if not rows:
        raise SystemExit('no Python functions in measured scope')
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    rows.sort(key=lambda r: (r['crap'] is None, -(r['crap'] or 0), r['path'], r['line']))
    with args.output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['revision', *rows[0]])
        writer.writeheader()
        writer.writerows(dict(revision=revision, **row) for row in rows)
    print(f'Python files={len(paths)} functions={len(rows)} measured={sum(r["crap"] is not None for r in rows)} unknown={sum(r["crap"] is None for r in rows)}')
    for row in rows[:10]:
        print(row)


if __name__ == '__main__':
    main()
