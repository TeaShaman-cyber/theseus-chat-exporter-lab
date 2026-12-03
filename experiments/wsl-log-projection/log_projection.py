import datetime
import hashlib
import json
import os
import pathlib
import re
import stat
import sys
import duckdb

MAX_FILE=8*1024*1024
MAX_TOTAL=64*1024*1024
MAX_LINE=65536
MAX_FILES=128
INSERT_BATCH_ROWS=512
HEADER=re.compile(rb'^\[?(\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d))\]?\s*+[-: ]*+\[?(TRACE|DEBUG|INFO|WARN(?:ING)?|ERROR|FATAL)\]?(?=\s|:|$)',re.I)
TAGS={k:re.compile(v,re.I) for k,v in {
    'conversation':rb'conversation',
    'type_error':rb'\bTypeError\b',
    'reference_error':rb'\bReferenceError\b',
    'syntax_error':rb'\bSyntaxError\b',
    'range_error':rb'\bRangeError\b',
    'electron':rb'\belectron\b',
    'renderer':rb'\brenderer\b',
    'timeout':rb'\btimeout\b|\btimed out\b',
    'io':rb'\b(?:EIO|ENOENT|ENOSPC)\b',
    'permission':rb'\b(?:EACCES|EPERM)\b|permission denied',
    'memory':rb'out of memory|\bENOMEM\b',
    'crash':rb'\b(?:crash(?:ed)?|segfault)\b'
}.items()}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def canonical(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()+b'\n'

def classify(line):
    if len(line)>MAX_LINE:
        return None,'UNKNOWN','','oversize'
    if not line.endswith(b'\n'):
        return None,'UNKNOWN','','incomplete'
    m=HEADER.match(line)
    tags='|'.join(sorted(k for k,v in TAGS.items() if v.search(line)))
    if not m:
        return None,'UNKNOWN',tags,'unknown_header'
    try:
        timestamp=datetime.datetime.fromisoformat(m[1].decode().replace('Z','+00:00')).astimezone(datetime.timezone.utc).isoformat()
    except ValueError:
        return None,'UNKNOWN',tags,'unknown_header'
    severity=m[2].decode().upper()
    return timestamp,('WARNING' if severity=='WARN' else severity),tags,'parsed'

def scan(root):
    root=pathlib.Path(root)
    if not root.is_dir() or root.is_symlink():
        raise ValueError('invalid log root')
    files=[]
    events=[]
    remaining=MAX_TOTAL
    limit=False
    errors=0
    def onerror(exc):
        nonlocal errors
        errors+=1
    for folder,dirs,names in os.walk(root,followlinks=False,onerror=onerror):
        dirs.sort()
        for name in sorted(names):
            p=pathlib.Path(folder)/name
            if p.suffix!='.log' or p.is_symlink():
                continue
            if len(files)>=MAX_FILES:
                limit=True
                break
            sid=digest(str(p.relative_to(root)).encode(errors='surrogateescape'))
            try:
                fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
                with os.fdopen(fd,'rb') as f:
                    before=os.fstat(f.fileno())
                    if not stat.S_ISREG(before.st_mode):
                        files.append((sid,None,None,'nonregular'))
                        continue
                    if before.st_size>min(MAX_FILE,remaining):
                        files.append((sid,None,before.st_size,'size_limit'))
                        continue
                    data=f.read(min(MAX_FILE,remaining)+1)
                    after=os.fstat(f.fileno())
                if len(data)>min(MAX_FILE,remaining):
                    files.append((sid,None,len(data),'size_limit'))
                    continue
                remaining-=len(data)
                state='stable_read' if (before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns) and len(data)==before.st_size else 'changed_during_read'
                files.append((sid,digest(data),len(data),state))
                if len(events)+data.count(b'\n')+bool(data and not data.endswith(b'\n'))>100000:
                    raise RuntimeError('diagnostic row limit exceeded')
                lines=data.split(b'\n')
                for i,line in enumerate(lines[:-1],1):
                    events.append((sid,i,*classify(line+b'\n')))
                if lines[-1]:
                    events.append((sid,len(lines),*classify(lines[-1])))
            except OSError:
                files.append((sid,None,None,'unreadable'))
        if limit:
            break
    return {'schema_version':1,'files':sorted(files),'events':sorted(events),'file_limit_reached':limit,'directory_errors':errors}

SCHEMAS={
    'source_files': 'source_id VARCHAR PRIMARY KEY, sha256 VARCHAR, captured_bytes BIGINT, read_state VARCHAR',
    'events':'source_id VARCHAR,line_no BIGINT,event_time VARCHAR,severity VARCHAR,categories VARCHAR,parse_state VARCHAR,PRIMARY KEY(source_id,line_no)'
}

def private_output_path(path):
    """Require a trusted, existing private directory for local output."""
    path=pathlib.Path(path).absolute()
    parent=path.parent
    if '..' in path.parts or parent.resolve(strict=True)!=parent:
        raise ValueError('invalid output parent')
    info=parent.stat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.geteuid() or info.st_mode & 0o077:
        raise ValueError('output parent must be an operator-owned private directory')
    return path


def publish(obs,out):
    out=private_output_path(out)
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    frozen=canonical(obs)
    (out/'observation.json').write_bytes(frozen)
    rows={'source_files':obs['files'],'events':obs['events']}
    with duckdb.connect(str(out/'diagnostics.duckdb')) as db:
        db.execute('SET threads=1')
        db.execute("SET memory_limit='256MB'")
        db.execute('BEGIN TRANSACTION')
        for table,schema in SCHEMAS.items():
            db.execute('CREATE TABLE '+table+'('+schema+')')
            values=rows[table]
            for offset in range(0,len(values),INSERT_BATCH_ROWS):
                batch=values[offset:offset+INSERT_BATCH_ROWS]
                placeholders='('+','.join('?' for _ in batch[0])+')'
                db.execute('INSERT INTO '+table+' VALUES '+','.join([placeholders]*len(batch)),
                           [value for row in batch for value in row])
            parquet=str(out/(table+'.parquet'))
            db.execute('COPY (SELECT * FROM '+table+' ORDER BY ALL) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)',[parquet])
            for left,right in ((table,'read_parquet(?)'),('read_parquet(?)',table)):
                if db.execute('SELECT count(*) FROM (SELECT * FROM '+left+' EXCEPT ALL SELECT * FROM '+right+')',[parquet]).fetchone()[0]!=0:
                    raise RuntimeError('parquet parity mismatch')
        db.execute("CREATE VIEW errors AS SELECT * FROM events WHERE severity IN ('ERROR','FATAL')")
        db.execute('COMMIT')
        db.execute('CHECKPOINT')
    with duckdb.connect(str(out/'diagnostics.duckdb'),read_only=True) as db:
        for table,values in rows.items():
            if db.execute('SELECT * FROM '+table+' ORDER BY source_id'+(',line_no' if table=='events' else '')).fetchall()!=[tuple(v) for v in values]:
                raise RuntimeError('database readback mismatch')
    manifest={'schema_version':1,'source_code_sha256':digest(pathlib.Path(__file__).read_bytes()),'logical_sha256':digest(frozen),'duckdb':duckdb.__version__,'python':sys.version.split()[0],'rows':{k:len(v) for k,v in rows.items()},'file_limit_reached':obs['file_limit_reached'],'directory_errors':obs['directory_errors'],'parquet_parity':'PASS','scope':'sanitized diagnostic projection only; not account history'}
    (out/'manifest.json').write_bytes(canonical(manifest))
    return manifest

if __name__=='__main__':
    if len(sys.argv)!=4:
        raise SystemExit('usage: log_projection.py LOG_DIR NEW_DIR_A NEW_DIR_B')
    obs=scan(sys.argv[1])
    a=publish(obs,sys.argv[2])
    b=publish(obs,sys.argv[3])
    if a!=b:
        raise RuntimeError('replay mismatch')
    print(json.dumps(a,sort_keys=True))
    print('REPLAY_PASS')
