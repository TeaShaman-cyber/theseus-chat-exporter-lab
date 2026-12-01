"""Single-site synthetic contract mutants, isolated from the working tree."""
import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
EVIDENCE = "internal/evidence/observation.go"
CLI = "cmd/chat-exporter/main.go"
MUTANTS = [
    ("missing-source", EVIDENCE, 'o.Source == "" || ', ""),
    ("missing-conversation", EVIDENCE, 'o.Conversation == "" || ', ""),
    ("missing-message", EVIDENCE, ' || o.Message == ""', ""),
    ("cross-source", EVIDENCE, "identity{o.Source, o.Conversation, o.Message}", 'identity{"", o.Conversation, o.Message}'),
    ("cross-conversation", EVIDENCE, "identity{o.Source, o.Conversation, o.Message}", 'identity{o.Source, "", o.Message}'),
    ("cross-message", EVIDENCE, "identity{o.Source, o.Conversation, o.Message}", 'identity{o.Source, o.Conversation, ""}'),
    ("ignore-conflict", EVIDENCE, "previous != o.Text", "previous == o.Text"),
    ("duplicate-output", EVIDENCE, "continue", "result = append(result, o); continue"),
    ("skip-utf8-validation", CLI, "jsontext.AllowInvalidUTF8(false)", "jsontext.AllowInvalidUTF8(true)"),
    ("allow-duplicate-keys", CLI, "jsontext.AllowDuplicateNames(false)", "jsontext.AllowDuplicateNames(true)"),
    ("allow-unknown-keys", CLI, "jsonv2.RejectUnknownMembers(true)", "jsonv2.RejectUnknownMembers(false)"),
    ("skip-input-size", CLI, "len(raw) > maxInputBytes", "len(raw) < 0"),
    ("false-completeness", CLI, 'Coverage: "unknown"', 'Coverage: "complete"'),
]

def test(work, *args):
    return subprocess.run(["go", "test", "./...", "-count=1", *args], cwd=work, text=True,
                          capture_output=True, timeout=120)

def main():
    with tempfile.TemporaryDirectory(prefix="exporter-mutation-") as temp:
        work = pathlib.Path(temp)
        for directory in ("cmd", "internal"):
            shutil.copytree(ROOT / directory, work / directory)
        shutil.copy2(ROOT / "go.mod", work)
        baseline = test(work)
        if baseline.returncode:
            raise RuntimeError("baseline failed: " + baseline.stdout + baseline.stderr)
        results = []
        for name, path, old, new in MUTANTS:
            target = work / path
            original = target.read_text()
            if original.count(old) != 1:
                raise RuntimeError(f"{name}: source drift")
            try:
                target.write_text(original.replace(old, new))
                compile_result = test(work, "-run", "^$")
                if compile_result.returncode:
                    raise RuntimeError(f"{name}: invalid mutant: {compile_result.stdout}{compile_result.stderr}")
                result = test(work)
                status = ("SURVIVED" if result.returncode == 0 else
                          "KILLED" if "--- FAIL:" in result.stdout else "UNKNOWN")
                results.append(status)
                print(name, status, flush=True)
            finally:
                target.write_text(original)
        print(f"killed={results.count('KILLED')}/{len(results)}")
        return int(any(status != "KILLED" for status in results))

if __name__ == "__main__":
    raise SystemExit(main())
