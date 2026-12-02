"""Refresh a bounded local diagnostic view; never modify vendor logs."""
import datetime
import fcntl
import json
import os
from pathlib import Path
import tempfile
import sys
import duckdb
from log_projection import scan, publish, digest

def refresh(root, dest):
    root, dest = Path(root), Path(dest)
    if dest.is_symlink() or not dest.parent.is_dir():
        raise ValueError('invalid destination')
    with (dest.parent / '.refresh.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        start = datetime.datetime.now(datetime.timezone.utc).isoformat()
        obs = scan(root)
        if not obs['files'] or obs['file_limit_reached'] or obs['directory_errors'] or any(f[3] != 'stable_read' for f in obs['files']):
            raise RuntimeError('incomplete source scan; previous database retained')
        with tempfile.TemporaryDirectory(prefix='.refresh-', dir=dest.parent) as tmp:
            out = Path(tmp) / 'projection'
            receipt = publish(obs, out)
            db_path = out / 'diagnostics.duckdb'
            with duckdb.connect(str(db_path)) as db:
                db.execute('create table refresh_receipt(captured_at timestamptz, logical_sha256 varchar, projector_sha256 varchar, refresher_sha256 varchar, events bigint, files bigint)')
                row = [start, receipt['logical_sha256'], receipt['source_code_sha256'], digest(Path(__file__).read_bytes()), receipt['rows']['events'], receipt['rows']['source_files']]
                db.execute('insert into refresh_receipt values (?,?,?,?,?,?)', row)
                db.execute('checkpoint')
            with duckdb.connect(str(db_path), read_only=True) as db:
                if db.execute('select count(*) from events').fetchone()[0] != row[4] or db.execute('select count(*) from source_files').fetchone()[0] != row[5] or db.execute('select logical_sha256 from refresh_receipt').fetchone()[0] != row[1]:
                    raise RuntimeError('refresh receipt mismatch')
            os.chmod(db_path, 0o600)
            os.replace(db_path, dest)
    return {'events': row[4], 'files': row[5], 'captured_at': start, 'logical_sha256': row[1]}

if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: refresh_diagnostics.py LOG_DIR DEST_DB')
    print(json.dumps(refresh(sys.argv[1], sys.argv[2]), sort_keys=True))
