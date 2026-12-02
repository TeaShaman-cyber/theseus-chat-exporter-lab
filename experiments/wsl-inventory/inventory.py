import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path
import duckdb

def collect(paths):
    if len(set(paths)) != len(paths):
        raise ValueError('duplicate package entries')
    rows=[]
    for name in sorted(paths):
        p=Path(name)
        s=p.lstat()
        if stat.S_ISREG(s.st_mode):
            kind,size,target='file',s.st_size,None
        elif stat.S_ISDIR(s.st_mode):
            kind,size,target='directory',None,None
        elif stat.S_ISLNK(s.st_mode):
            kind,size,target='symlink',None,os.readlink(p)
        else:
            kind,size,target='other',None,None
        rows.append((name,kind,size,target))
    return rows

def digest(rows):
    h=hashlib.sha256()
    for row in rows:
        h.update(json.dumps(row,ensure_ascii=True,separators=(',',':')).encode()+bytes([10]))
    return h.hexdigest()

def publish(rows,out,package,version):
    out=Path(out)
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    db=duckdb.connect(str(out/'inventory.duckdb'))
    try:
        db.execute('SET threads=1')
        db.execute("SET memory_limit='256MB'")
        db.execute('CREATE TABLE files(path VARCHAR PRIMARY KEY,kind VARCHAR NOT NULL,size_bytes BIGINT,link_target VARCHAR)')
        db.executemany('INSERT INTO files VALUES (?,?,?,?)',rows)
        observed=db.execute('SELECT * FROM files ORDER BY path').fetchall()
        if observed!=rows:
            raise RuntimeError('database readback mismatch')
        parquet=str(out/'files.parquet')
        db.execute("COPY (SELECT * FROM files ORDER BY path) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)",[parquet])
        for a,b in [('files','read_parquet(?)'),('read_parquet(?)','files')]:
            n=db.execute('SELECT count(*) FROM (SELECT * FROM '+a+' EXCEPT ALL SELECT * FROM '+b+')',[parquet]).fetchone()[0]
            if n: raise RuntimeError('parquet parity mismatch')
        db.execute('CREATE VIEW file_summary AS SELECT kind,count(*) AS entries,sum(size_bytes) AS bytes FROM files GROUP BY kind')
        db.execute('CHECKPOINT')
    finally:
        db.close()
    with duckdb.connect(str(out/'inventory.duckdb'),read_only=True) as db:
        if digest(db.execute('SELECT * FROM files ORDER BY path').fetchall())!=digest(rows):
            raise RuntimeError('persistent digest mismatch')
    manifest={'schema_version':1,'package':package,'version':version,'scope':'package manager listed paths; lstat metadata only; no file contents','row_count':len(rows),'logical_sha256':digest(rows),'extractor_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'duckdb':duckdb.__version__,'python':sys.version.split()[0],'parquet_parity':'PASS'}
    with (out/'manifest.json').open('x') as f:
        json.dump(manifest,f,sort_keys=True,indent=2)
    return manifest

def main():
    if len(sys.argv)!=2:
        raise SystemExit('usage: inventory.py NEW_OUTPUT_DIRECTORY')
    package='chatgpt'
    version=subprocess.check_output(['dpkg-query','-W','-f=${Version}',package],text=True).strip()
    paths=subprocess.check_output(['dpkg-query','-L',package],text=True).splitlines()
    rows=collect(paths)
    if subprocess.check_output(['dpkg-query','-W','-f=${Version}',package],text=True).strip()!=version:
        raise RuntimeError('package version changed during extraction')
    print(json.dumps(publish(rows,Path(sys.argv[1]),package,version),sort_keys=True))
if __name__=='__main__': main()
