import datetime
import hashlib
import json
import pathlib
import subprocess
import sys
import duckdb

GROUPS=('ChatGPT','codex')
META=('schema_version','observed_at','package_version','mem_total_kib','mem_available_kib','scan_unreadable')
GROUP_COLUMNS=('name','process_count','rss_readable','rss_kib','pss_readable','pss_kib')

def summarize(observations):
    groups={name:[] for name in GROUPS}
    for name,rss,pss in observations:
        if name in groups:
            groups[name].append((rss,pss))
    out=[]
    for name in GROUPS:
        values=groups[name]
        count=len(values)
        row=[name,count]
        for col in (0,1):
            known=[v[col] for v in values if v[col] is not None]
            if any(type(x) is not int or x<0 for x in known):
                raise ValueError('invalid metric')
            row.extend((len(known),sum(known) if len(known)==count else None))
        out.append(tuple(row))
    return out

def kib_field(path, key):
    try:
        for line in path.read_text().splitlines():
            field,sep,value=line.partition(':')
            if field==key:
                parts=value.split()
                if len(parts)!=2 or parts[1]!='kB':
                    return None
                n=int(parts[0])
                return n if n>=0 else None
    except (OSError,ValueError):
        pass
    return None

def capture():
    proc=pathlib.Path('/proc')
    rows=[]
    unreadable=0
    observed_at=datetime.datetime.now(datetime.timezone.utc).isoformat()
    for path in sorted(proc.iterdir(),key=lambda p:p.name):
        if not path.name.isdecimal():
            continue
        try:
            name=(path/'comm').read_text().strip()
        except OSError:
            unreadable+=1
            continue
        if name not in GROUPS:
            continue
        rss=kib_field(path/'status','VmRSS')
        pss=kib_field(path/'smaps_rollup','Pss')
        try:
            if (path/'comm').read_text().strip()!=name:
                rss=pss=None
        except OSError:
            rss=pss=None
        rows.append((name,rss,pss))
    mem=proc/'meminfo'
    return dict(schema_version=1,observed_at=observed_at,
        package_version=subprocess.check_output(['dpkg-query','-W','-f='+chr(36)+'{Version}','chatgpt'],text=True).strip(),
        mem_total_kib=kib_field(mem,'MemTotal'),
        mem_available_kib=kib_field(mem,'MemAvailable'),
        scan_unreadable=unreadable,groups=summarize(rows))

def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode()+b'\n'

def validate(obs):
    if set(obs)-set(META)-{'groups'} or not set(META[:-1])<=set(obs) or 'groups' not in obs:
        raise ValueError('invalid observation fields')
    if obs['schema_version']!=1:
        raise ValueError('invalid schema')
    if not isinstance(obs['observed_at'],str) or not isinstance(obs['package_version'],str):
        raise ValueError('invalid provenance')
    meta=tuple(obs.get(key) for key in META)
    for value in meta[3:]:
        if value is not None and (type(value) is not int or value<0):
            raise ValueError('invalid metadata metric')
    if meta[3] is not None and meta[4] is not None and meta[4]>meta[3]:
        raise ValueError('invalid host memory')
    groups=[tuple(row) for row in obs['groups']]
    if len(groups)!=len(GROUPS) or [row[0] for row in groups]!=list(GROUPS):
        raise ValueError('invalid groups')
    for row in groups:
        if len(row)!=6 or type(row[1]) is not int or row[1]<0:
            raise ValueError('invalid count')
        for seen,total in ((row[2],row[3]),(row[4],row[5])):
            if type(seen) is not int or not 0<=seen<=row[1]:
                raise ValueError('invalid readable count')
            if seen==row[1]:
                if type(total) is not int or total<0 or (row[1]==0 and total!=0):
                    raise ValueError('invalid total')
            elif total is not None:
                raise ValueError('incomplete total must be null')
    return meta,groups

def publish(observation,out):
    meta,groups=validate(observation)
    frozen=dict(zip(META,meta),groups=groups)
    encoded=canonical(frozen)
    out=pathlib.Path(out)
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    (out/'observation.json').write_bytes(encoded)
    db=duckdb.connect(str(out/'telemetry.duckdb'))
    expected={'sample':[meta],'process_groups':groups}
    try:
        db.execute('SET threads=1')
        db.execute("SET memory_limit='256MB'")
        db.execute('CREATE TABLE sample(schema_version INTEGER,observed_at VARCHAR,package_version VARCHAR,mem_total_kib BIGINT,mem_available_kib BIGINT,scan_unreadable BIGINT)')
        db.execute('CREATE TABLE process_groups(name VARCHAR PRIMARY KEY,process_count BIGINT,rss_readable BIGINT,rss_kib BIGINT,pss_readable BIGINT,pss_kib BIGINT)')
        db.execute('INSERT INTO sample VALUES (?,?,?,?,?,?)',meta)
        db.executemany('INSERT INTO process_groups VALUES (?,?,?,?,?,?)',groups)
        for table in expected:
            file=str(out/(table+'.parquet'))
            db.execute('COPY (SELECT * FROM '+table+' ORDER BY ALL) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)',[file])
            for left,right in ((table,'read_parquet(?)'),('read_parquet(?)',table)):
                if db.execute('SELECT count(*) FROM (SELECT * FROM '+left+' EXCEPT ALL SELECT * FROM '+right+')',[file]).fetchone()[0]:
                    raise RuntimeError('parquet parity mismatch')
        db.execute('CHECKPOINT')
    finally:
        db.close()
    with duckdb.connect(str(out/'telemetry.duckdb'),read_only=True) as db:
        for table,rows in expected.items():
            if db.execute('SELECT * FROM '+table+' ORDER BY ALL').fetchall()!=rows:
                raise RuntimeError('database readback mismatch')
    manifest={'schema_version':1,'scope':'aggregate OS resource counters; no process arguments or profile data','logical_sha256':hashlib.sha256(encoded).hexdigest(),'extractor_sha256':hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),'duckdb':duckdb.__version__,'python':sys.version.split()[0],'rows':{k:len(v) for k,v in expected.items()},'parquet_parity':'PASS'}
    (out/'manifest.json').write_bytes(canonical(manifest))
    return manifest

def main():
    if len(sys.argv)==3 and sys.argv[1]=='capture':
        obs=capture(); out=sys.argv[2]
    elif len(sys.argv)==4 and sys.argv[1]=='replay':
        obs=json.loads(pathlib.Path(sys.argv[2]).read_text()); out=sys.argv[3]
    else:
        raise SystemExit('usage: telemetry.py capture NEW_DIR | replay OBSERVATION_JSON NEW_DIR')
    print(json.dumps(publish(obs,out),sort_keys=True))

if __name__=='__main__': main()
