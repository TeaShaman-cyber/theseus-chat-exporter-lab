"""Independent actual Session Search importer oracle; run in isolated temp dir."""
import pathlib
import sqlite3
import zipfile
from session_search.artifact import normalize_artifact

a = normalize_artifact(pathlib.Path("artifact.zip"))
assert a.coverage_state == "PARTIAL_SESSION_SLICE" and a.has_previous_page and a.has_next_page
assert a.source_adapter == "chat-exporter" and a.source_conversation_id is None
assert len(a.messages) == 3 and a.duplicate_message_occurrences == 0
assert all(m.message_id is None and m.create_time is None for m in a.messages)
assert [m.text for m in a.messages] == ["same text", "answer", "same text"]
with sqlite3.connect("test.sqlite") as db:
    assert db.execute("select count(*) from messages_fts").fetchone()[0] == 3
    assert db.execute("select count(*) from messages where text='same text'").fetchone()[0] == 2
with zipfile.ZipFile("artifact.zip") as old, zipfile.ZipFile("tampered.zip", "w") as new:
    for name in old.namelist():
        new.writestr(name, old.read(name) + (b"!" if name == "source/capture.json" else b""))
try:
    normalize_artifact(pathlib.Path("tampered.zip"))
except ValueError as exc:
    assert "size mismatch" in str(exc)
    print("tamper rejection:", str(exc))
else:
    raise AssertionError("tamper accepted")
print("PASS: partial coverage, no guessed IDs/times, repeated content preserved, FTS 3 rows, tamper rejected")
