"""Report advisory CRAP from pinned gocyclo and Go statement coverage."""
import csv
import subprocess
import sys

def run(*args):
    return subprocess.check_output(args, text=True)

def main(profile, output, *roots):
    roots = roots or ("cmd", "internal")
    module = run("go", "list", "-m").strip() + "/"
    coverage = {}
    for line in run("go", "tool", "cover", "-func", profile).splitlines():
        location, _, percent = line.split()
        if location == "total:":
            continue
        path, lineno, _ = location.rsplit(":", 2)
        coverage[path.removeprefix(module), int(lineno)] = float(percent.rstrip("%")) / 100
    rows = []
    for line in run("go", "run", "github.com/fzipp/gocyclo/cmd/gocyclo@v0.6.0", "-ignore", r"_test\.go$", *roots).splitlines():
        complexity, _, function, location = line.split()
        path, lineno, _ = location.rsplit(":", 2)
        key = (path, int(lineno))
        cc = int(complexity)
        cov = coverage.get(key)
        rows.append((path, int(lineno), function, cc, cov, None if cov is None else cc + cc**2 * (1-cov)**3))
    if not rows:
        raise SystemExit("no functions measured")
    with open(output, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["path", "line", "function", "complexity", "statement_coverage", "crap"])
        writer.writerows(sorted(rows))
    print("functions:", len(rows), "matched coverage:", sum(row[4] is not None for row in rows))
    for row in rows:
        print(row)

if __name__ == "__main__":
    main(*sys.argv[1:])
