import hashlib
import json
import os
import re
import stat
import struct
import subprocess
import sys
from pathlib import Path
import duckdb

ASARS=(Path("/usr/lib/chatgpt/resources/app.asar"),Path("/usr/lib/chatgpt/resources/webview.asar"))

def parse_asar(path):
    path=Path(path)
    size=path.stat().st_size
    with path.open("rb") as f:
        prefix=f.read(16)
        if len(prefix)!=16:
            raise ValueError("short ASAR header")
        marker,header_pickle,inner_pickle,json_size=struct.unpack("<IIII",prefix)
        if marker!=4 or header_pickle<8 or inner_pickle+4!=header_pickle or json_size<=0:
            raise ValueError("unsupported ASAR header")
        raw=f.read(json_size)
    data_offset=8+header_pickle
    if data_offset<16+json_size or data_offset>size:
        raise ValueError("invalid ASAR data offset")
    try:
        root=json.loads(raw)
    except Exception as exc:
        raise ValueError("invalid ASAR JSON header") from exc
    if not isinstance(root,dict) or not isinstance(root.get("files"),dict):
        raise ValueError("invalid ASAR root")
    return {"files":root["files"],"header_json_size":json_size,"data_offset":data_offset,"file_size":size,"header_sha256":hashlib.sha256(raw).hexdigest()}

def flatten_entries(files,prefix=""):
    rows=[]
    for name in sorted(files):
        if "/" in name or name in ("",".",".."):
            raise ValueError("invalid ASAR entry name")
        entry=files[name]
        if not isinstance(entry,dict):
            raise ValueError("invalid ASAR entry")
        path=f"{prefix}/{name}" if prefix else name
        is_dir="files" in entry
        integrity=entry.get("integrity") or {}
        rows.append({"path":path,"kind":"directory" if is_dir else "file","size":None if is_dir else int(entry.get("size",0)),"offset":None if is_dir or entry.get("offset") is None else int(entry["offset"]),"unpacked":bool(entry.get("unpacked",False)),"executable":bool(entry.get("executable",False)),"integrity_algorithm":integrity.get("algorithm"),"integrity_hash":integrity.get("hash"),"integrity_block_size":integrity.get("blockSize")})
        if is_dir:
            child=entry["files"]
            if not isinstance(child,dict):
                raise ValueError("invalid ASAR directory")
            rows.extend(flatten_entries(child,path))
    return rows

def read_asar_entry(path,meta,row):
    if row["kind"]!="file":
        raise ValueError("not a file")
    if row["unpacked"]:
        raise ValueError("unpacked entry is outside archive payload")
    if row["offset"] is None or row["size"] is None:
        raise ValueError("missing ASAR file location")
    start=meta["data_offset"]+row["offset"]
    end=start+row["size"]
    if start<meta["data_offset"] or end>meta["file_size"]:
        raise ValueError("ASAR file outside archive")
    with Path(path).open("rb") as f:
        f.seek(start)
        data=f.read(row["size"])
    if len(data)!=row["size"]:
        raise ValueError("short ASAR file")
    alg=row.get("integrity_algorithm")
    expected=row.get("integrity_hash")
    if alg or expected:
        if alg!="SHA256" or not expected:
            raise ValueError("unsupported integrity contract")
        if hashlib.sha256(data).hexdigest()!=expected:
            raise ValueError("ASAR integrity mismatch")
    return data

def dependency_rows(archive,manifest_path,obj):
    src=obj.get("name") or manifest_path
    out=[]
    for field,kind in (("dependencies","runtime"),("optionalDependencies","optional"),("devDependencies","dev"),("peerDependencies","peer")):
        value=obj.get(field) or {}
        if not isinstance(value,dict):
            raise ValueError("invalid dependency map")
        for dep in sorted(value):
            ver=value[dep]
            if not isinstance(ver,str):
                ver=json.dumps(ver,sort_keys=True,separators=(",",":"))
            out.append((archive,manifest_path,src,dep,ver,kind))
    return out

STATIC_MARKERS=(
    "include_full_history",
    "current_node",
    "desktop-chat-search",
    "local_thread_catalog",
    "local_thread_catalog_history_coverage",
    "thread_timeline_ledger",
    "better-sqlite3",
    "codex.db",
)

def _js_string_literals(data):
    rows=[]
    i=0
    n=len(data)
    while i<n:
        quote=data[i]
        if quote not in (34,39,96):
            i+=1
            continue
        start=i
        i+=1
        buf=bytearray()
        escaped=False
        while i<n:
            b=data[i]
            if escaped:
                buf.append(92)
                buf.append(b)
                escaped=False
                i+=1
                continue
            if b==92:
                escaped=True
                i+=1
                continue
            if b==quote:
                rows.append((start,i+1,bytes(buf)))
                i+=1
                break
            buf.append(b)
            i+=1
        else:
            break
    return rows

def scan_js_literals(path,data):
    if not isinstance(data,(bytes,bytearray)):
        raise TypeError('JS input must be bytes')
    raw=bytes(data)
    routes={}
    indexed={}
    route_patterns=(
        re.compile(rb'"(/(?:conversations?|global/search)(?:\\.|[^"\\\r\n]){0,500})"'),
        re.compile(rb"'(/(?:conversations?|global/search)(?:\\.|[^'\\\r\n]){0,500})'"),
        re.compile(rb'`(/(?:conversations?|global/search)(?:\\.|[^`\\\r\n]){0,500})`'),
    )
    indexed_patterns=(
        re.compile(rb'indexedDB\.open\s*\(\s*"((?:\\.|[^"\\\r\n]){1,200})"'),
        re.compile(rb"indexedDB\.open\s*\(\s*'((?:\\.|[^'\\\r\n]){1,200})'"),
        re.compile(rb'indexedDB\.open\s*\(\s*`((?:\\.|[^`\\\r\n]){1,200})`'),
    )
    for pattern in route_patterns:
        for match in pattern.finditer(raw):
            try:
                value=match.group(1).decode('utf-8')
            except UnicodeDecodeError:
                continue
            routes[value]=routes.get(value,0)+1
    for pattern in indexed_patterns:
        for match in pattern.finditer(raw):
            try:
                value=match.group(1).decode('utf-8')
            except UnicodeDecodeError:
                continue
            indexed[value]=indexed.get(value,0)+1
    low=raw.lower()
    markers=[]
    for marker in STATIC_MARKERS:
        count=low.count(marker.lower().encode())
        if count:
            markers.append((path,marker,count))
    return {
        'routes':[(path,name,routes[name]) for name in sorted(routes)],
        'indexeddb_names':[(path,name,indexed[name]) for name in sorted(indexed)],
        'markers':markers,
    }

def collect_static_js():
    route_rows=[]
    indexed_rows=[]
    marker_rows=[]
    for archive in ASARS:
        meta=parse_asar(archive)
        for row in flatten_entries(meta['files']):
            if row['kind']!='file' or row['unpacked'] or not row['path'].endswith(('.js','.mjs','.cjs')):
                continue
            result=scan_js_literals(row['path'],read_asar_entry(archive,meta,row))
            route_rows.extend((str(archive),path,route,count) for path,route,count in result['routes'])
            indexed_rows.extend((str(archive),path,name,count) for path,name,count in result['indexeddb_names'])
            marker_rows.extend((str(archive),path,marker,count) for path,marker,count in result['markers'])
    return sorted(route_rows),sorted(indexed_rows),sorted(marker_rows)

def logical_digest(rows):
    h=hashlib.sha256()
    for row in rows:
        h.update(json.dumps(row,ensure_ascii=True,separators=(",",":"),sort_keys=False).encode()+b"\n")
    return h.hexdigest()

def collect_asar():
    entries=[]; manifests=[]; deps=[]; archives=[]
    for archive in ASARS:
        meta=parse_asar(archive)
        flat=flatten_entries(meta["files"])
        archives.append((str(archive),meta["file_size"],meta["header_json_size"],meta["data_offset"],meta["header_sha256"],len(flat)))
        for r in flat:
            entries.append((str(archive),r["path"],r["kind"],r["size"],r["offset"],r["unpacked"],r["executable"],r["integrity_algorithm"],r["integrity_hash"],r["integrity_block_size"]))
        for r in flat:
            if r["kind"]=="file" and r["path"].endswith("package.json") and not r["unpacked"]:
                data=read_asar_entry(archive,meta,r)
                try:
                    obj=json.loads(data)
                except Exception as exc:
                    raise ValueError(f"invalid package manifest: {archive}:{r['path']}") from exc
                if not isinstance(obj,dict):
                    raise ValueError("package manifest is not object")
                manifests.append((str(archive),r["path"],obj.get("name"),obj.get("version"),obj.get("productName"),obj.get("main"),obj.get("type"),bool(obj.get("private",False))))
                deps.extend(dependency_rows(str(archive),r["path"],obj))
    return sorted(archives),sorted(entries),sorted(manifests),sorted(deps)

def collect_elf():
    paths=subprocess.check_output(["dpkg-query","-L","chatgpt"],text=True).splitlines()
    binaries=[]; needed=[]
    soname_re=re.compile(r"\(SONAME\).*\[(.*?)\]")
    needed_re=re.compile(r"\(NEEDED\).*\[(.*?)\]")
    for name in sorted(set(paths)):
        p=Path(name)
        try:
            s=p.lstat()
        except FileNotFoundError:
            continue
        if not stat.S_ISREG(s.st_mode):
            continue
        with p.open("rb") as f:
            if f.read(4)!=b"\x7fELF":
                continue
        proc=subprocess.run(["readelf","-d",str(p)],text=True,capture_output=True,timeout=30)
        if proc.returncode!=0:
            raise RuntimeError(f"readelf failed: {p}")
        soname=None; libs=[]
        for line in proc.stdout.splitlines():
            m=soname_re.search(line)
            if m: soname=m.group(1)
            m=needed_re.search(line)
            if m: libs.append(m.group(1))
        binaries.append((str(p),s.st_size,soname,len(libs)))
        for lib in sorted(libs):
            needed.append((str(p),lib))
    return sorted(binaries),sorted(needed)

def source_sha256(path=None):
    source=Path(__file__) if path is None else Path(path)
    return hashlib.sha256(source.read_bytes()).hexdigest()

def package_identity():
    version_format="-f="+"$"+"{Version}"
    version_before=subprocess.check_output(
        ["dpkg-query","-W",version_format,"chatgpt"],text=True
    ).strip()
    control_path=Path(subprocess.check_output(
        ["dpkg-query","--control-path","chatgpt","md5sums"],text=True
    ).strip())
    declared_before=hashlib.sha256(control_path.read_bytes()).hexdigest()
    paths=subprocess.check_output(["dpkg-query","-L","chatgpt"],text=True).splitlines()
    h=hashlib.sha256()
    for name in sorted(set(paths)):
        p=Path(name)
        try:
            s=p.lstat()
        except FileNotFoundError:
            record=(name,"missing")
        else:
            mode=stat.S_IMODE(s.st_mode)
            if stat.S_ISREG(s.st_mode):
                record=(name,"file",mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
            elif stat.S_ISLNK(s.st_mode):
                record=(name,"symlink",mode,os.readlink(p),s.st_mtime_ns,s.st_ctime_ns)
            elif stat.S_ISDIR(s.st_mode):
                record=(name,"directory")
            else:
                record=(name,"other",mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        h.update(json.dumps(record,ensure_ascii=True,separators=(",",":")).encode()+b"\n")
    version_after=subprocess.check_output(
        ["dpkg-query","-W",version_format,"chatgpt"],text=True
    ).strip()
    declared_after=hashlib.sha256(control_path.read_bytes()).hexdigest()
    if version_after!=version_before or declared_after!=declared_before:
        raise RuntimeError("package changed while reading identity")
    return (version_before,declared_before,h.hexdigest())

def create_table(db,name,ddl,rows):
    db.execute(f"CREATE TABLE {name}({ddl})")
    if rows:
        qs=",".join("?" for _ in rows[0])
        db.executemany(f"INSERT INTO {name} VALUES ({qs})",rows)

def publish(out,source_path=None,package_version=None):
    source=Path(__file__) if source_path is None else Path(source_path)
    extractor_sha=source_sha256(source)
    package_start=None if package_version is not None else package_identity()
    version=package_version if package_version is not None else package_start[0]
    out=Path(out)
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    archives,entries,manifests,deps=collect_asar()
    binaries,needed=collect_elf()
    routes,indexeddb_names,markers=collect_static_js()
    tables={
      "asar_archives":(archives,"archive VARCHAR PRIMARY KEY,file_size BIGINT,header_json_size BIGINT,data_offset BIGINT,header_sha256 VARCHAR,entry_count BIGINT"),
      "asar_entries":(entries,"archive VARCHAR,path VARCHAR,kind VARCHAR,size_bytes BIGINT,offset_bytes BIGINT,unpacked BOOLEAN,executable BOOLEAN,integrity_algorithm VARCHAR,integrity_hash VARCHAR,integrity_block_size BIGINT,PRIMARY KEY(archive,path)"),
      "package_manifests":(manifests,"archive VARCHAR,path VARCHAR,name VARCHAR,version VARCHAR,product_name VARCHAR,main VARCHAR,type VARCHAR,private BOOLEAN,PRIMARY KEY(archive,path)"),
      "dependency_edges":(deps,"archive VARCHAR,manifest_path VARCHAR,source_name VARCHAR,dependency_name VARCHAR,version_constraint VARCHAR,dependency_kind VARCHAR"),
      "elf_binaries":(binaries,"path VARCHAR PRIMARY KEY,size_bytes BIGINT,soname VARCHAR,needed_count BIGINT"),
      "elf_needed":(needed,"binary_path VARCHAR,library VARCHAR,PRIMARY KEY(binary_path,library)"),
      "static_routes":(routes,"archive VARCHAR,path VARCHAR,route VARCHAR,occurrences BIGINT,PRIMARY KEY(archive,path,route)"),
      "indexeddb_names":(indexeddb_names,"archive VARCHAR,path VARCHAR,database_name VARCHAR,occurrences BIGINT,PRIMARY KEY(archive,path,database_name)"),
      "static_markers":(markers,"archive VARCHAR,path VARCHAR,marker VARCHAR,occurrences BIGINT,PRIMARY KEY(archive,path,marker)"),
    }
    db=duckdb.connect(str(out/"semantic.duckdb"))
    try:
        db.execute("SET threads=1")
        db.execute("SET memory_limit='256MB'")
        db.execute("BEGIN TRANSACTION")
        for name,(rows,ddl) in tables.items():
            create_table(db,name,ddl,rows)
            parquet=str(out/(name+".parquet"))
            db.execute(f"COPY (SELECT * FROM {name} ORDER BY ALL) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)",[parquet])
            for left,right in ((name,"read_parquet(?)"),("read_parquet(?)",name)):
                n=db.execute(f"SELECT count(*) FROM (SELECT * FROM {left} EXCEPT ALL SELECT * FROM {right})",[parquet]).fetchone()[0]
                if n:
                    raise RuntimeError(f"parquet mismatch: {name}")
        db.execute("CREATE VIEW component_summary AS SELECT archive,kind,count(*) entries,sum(size_bytes) bytes FROM asar_entries GROUP BY archive,kind")
        db.execute("COMMIT")
        db.execute("CHECKPOINT")
    finally:
        db.close()
    digests={name:logical_digest([list(x) for x in rows]) for name,(rows,ddl) in tables.items()}
    if package_start is not None:
        package_end=package_identity()
        if package_end!=package_start:
            raise RuntimeError("package changed during projection")
    if source_sha256(source)!=extractor_sha:
        raise RuntimeError("extractor changed during projection")
    manifest={"schema_version":1,"package":"chatgpt","version":version,"package_declared_md5sums_sha256":None if package_start is None else package_start[1],"package_path_metadata_sha256":None if package_start is None else package_start[2],"scope":"installed package static structure only; ASAR headers/manifests, ELF dynamic metadata, and bounded static JS literal routes/markers; no user profile or network","python":sys.version.split()[0],"duckdb":duckdb.__version__,"extractor_sha256":extractor_sha,"table_rows":{name:len(rows) for name,(rows,ddl) in tables.items()},"table_sha256":digests,"parquet_parity":"PASS"}
    with (out/"manifest.json").open("x") as f:
        json.dump(manifest,f,sort_keys=True,indent=2)
    return manifest

def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: semantic.py NEW_OUTPUT_DIRECTORY")
    print(json.dumps(publish(sys.argv[1]),sort_keys=True))

if __name__=="__main__":
    main()
