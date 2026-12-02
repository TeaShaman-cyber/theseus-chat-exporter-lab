"""Single-site contract mutants; baseline and compilation checked independently."""
import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent
MUTANTS = [
    ("duplicate-key", "jsontext.AllowDuplicateNames(false)", "jsontext.AllowDuplicateNames(true)"),
    ("invalid-unicode", "jsontext.AllowInvalidUTF8(false)", "jsontext.AllowInvalidUTF8(true)"),
    ("unknown-member", "jsonv2.RejectUnknownMembers(true)", "jsonv2.RejectUnknownMembers(false)"),
    ("gap-or-repeat", " || *m.Index != i+1", ""),
    ("bound", "len(raw) > maxInput", "len(raw) < 0"),
    ("false-coverage", '"has_previous_page": true', '"has_previous_page": false'),
    ("wrong-namespace", '"chat-exporter-capture-v1:" + hash(raw)', '"chat-exporter-capture-v1:constant"'),
    ("overwrite", "os.O_CREATE|os.O_EXCL", "os.O_CREATE|os.O_TRUNC"),
]

def test(work, *args):
    return subprocess.run(["go", "test", "./...", "-count=1", *args],
                          cwd=work, text=True, capture_output=True, timeout=120)

def main():
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        for name in ("main.go", "main_test.go", "go.mod"):
            shutil.copy2(ROOT / name, work)
        target = work / "main.go"
        source = target.read_text()
        if test(work).returncode:
            raise RuntimeError("baseline failed")
        failed = 0
        for name, old, new in MUTANTS:
            if source.count(old) != 1:
                raise RuntimeError(name + ": source drift")
            target.write_text(source.replace(old, new))
            if test(work, "-run", "^$").returncode:
                raise RuntimeError(name + ": invalid mutant")
            result = test(work)
            status = "SURVIVED" if result.returncode == 0 else (
                "KILLED" if "--- FAIL:" in result.stdout else "UNKNOWN")
            print(name, status, flush=True)
            failed += status != "KILLED"
        print(f"killed={len(MUTANTS)-failed}/{len(MUTANTS)}")
        return int(bool(failed))

if __name__ == "__main__":
    raise SystemExit(main())
