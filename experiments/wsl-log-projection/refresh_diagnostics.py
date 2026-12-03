"""Refresh a bounded local diagnostic view; never modify vendor logs."""
import datetime
import fcntl
import json
import os
import stat
from pathlib import Path
import tempfile
import sys
import duckdb
from log_projection import scan, publish, digest, private_output_path

def refresh(root, dest):
    root, dest = Path(root).resolve(), private_output_path(dest)
    if dest.is_symlink() or dest.parent.is_relative_to(root):
        raise ValueError('invalid destination')
    if dest.exists():
        info=dest.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.geteuid() or info.st_nlink!=1:
            raise ValueError('invalid existing destination')
    if dest.name=='.refresh.lock':
        raise ValueError('reserved destination')
    lock_fd=os.open(dest.parent / '.refresh.lock', os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    with os.fdopen(lock_fd, 'a') as lock:
        info=os.fstat(lock.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.geteuid() or info.st_nlink!=1 or info.st_mode & 0o077:
            raise ValueError('invalid lock')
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
