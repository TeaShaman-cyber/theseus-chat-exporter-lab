import hashlib
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

import duckdb

from semantic import _js_string_literals, parse_asar, flatten_entries, read_asar_entry

MIGRATION_ID = re.compile(r"^(?:legacy_\d+|\d{14}_[A-Za-z0-9_]+)$")
CREATE_TABLE = re.compile(
    r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\(",
    re.I,
)
CREATE_INDEX = re.compile(
    r"CREATE\s+(UNIQUE\s+)?INDEX\s+(?:IF\s+NOT\s+EXISTS\s+)?"
    r"([A-Za-z_][A-Za-z0-9_]*)\s+ON\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(",
    re.I,
)
HELPER_DEF = re.compile(
    rb'function\s+([A-Za-z_$][A-Za-z0-9_$]*)\([^)]*\)\{'
    rb'return\{kind:"addColumnIfMissing",table:'
)
STATIC_ARG = rb'"([^"\\]*(?:\\.[^"\\]*)*)"'
STATIC_CALL_SUFFIX = (
    rb'\(\s*' + STATIC_ARG + rb'\s*,\s*' + STATIC_ARG + rb'\s*,\s*'
    + STATIC_ARG + rb'\s*\)'
)


def _balanced_statement(text, match):
    opening=text.find("(",match.end()-1)
    if opening<0:
        return None
    depth=0
    quote=None
    escaped=False
    close=None
    for i in range(opening,len(text)):
        ch=text[i]
        if quote is not None:
            if escaped:
                escaped=False
            elif ch=="\\":
                escaped=True
            elif ch==quote:
                quote=None
            continue
        if ch in ("'",'"'):
            quote=ch
        elif ch=="(":
            depth+=1
        elif ch==")":
            depth-=1
            if depth==0:
                close=i+1
                break
    if close is None:
        return None
    tail=text[close:]
    suffix=re.match(r"\s*(WITHOUT\s+ROWID)?\s*;?",tail,re.I)
    without=bool(suffix and suffix.group(1))
    end=close+(suffix.end() if suffix else 0)
    return text[match.start():end],without


def _validated_table(path,text,match):
    result=_balanced_statement(text,match)
    if result is None:
        return None
    statement,without=result
    if "$"+"{" in statement:
        return None
    table=match.group(1)
    con=sqlite3.connect(":memory:")
    try:
        con.execute(statement)
        columns=con.execute('PRAGMA table_info("'+table+'")').fetchall()
    except sqlite3.Error:
        return None
    finally:
        con.close()
    if not columns:
        return None
    return {
        "path":path,
        "table":table,
        "without_rowid":without,
        "columns":[
            {
                "ordinal":int(c[0]),
                "name":c[1],
                "type":c[2],
                "not_null":bool(c[3]),
                "default_sql":c[4],
                "pk_ordinal":int(c[5]),
            }
            for c in columns
        ],
    }


def _decode_js_static(value):
    # Current helper arguments are identifiers/SQL fragments without escapes.
    # Reject escapes rather than silently reinterpret JavaScript semantics.
    if b"\\" in value:
        return None
    try:
        return value.decode("utf-8")
    except UnicodeDecodeError:
        return None


def scan_build_source(path,data):
    if not isinstance(data,(bytes,bytearray)):
        raise TypeError("source must be bytes")
    raw=bytes(data)
    migrations=set()
    tables=[]
    indexes=set()
    for _,_,literal in _js_string_literals(raw):
        try:
            text=literal.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if MIGRATION_ID.fullmatch(text):
            migrations.add((path,text))
        if "$"+"{" not in text:
            for match in CREATE_TABLE.finditer(text):
                row=_validated_table(path,text,match)
                if row is not None:
                    tables.append(row)
            for match in CREATE_INDEX.finditer(text):
                indexes.add((path,match.group(2),match.group(3),bool(match.group(1))))
    add_columns=set()
    for helper_raw in HELPER_DEF.findall(raw):
        helper=helper_raw.decode("ascii")
        pattern=re.compile(re.escape(helper_raw)+STATIC_CALL_SUFFIX)
        for match in pattern.finditer(raw):
            values=[_decode_js_static(x) for x in match.groups()]
            if any(x is None for x in values):
                continue
            add_columns.add((path,values[0],values[1],values[2]))
    # Deduplicate exact table schemas while preserving distinct migration-era versions.
    unique={}
    for row in tables:
        key=(
            row["path"],row["table"],row["without_rowid"],
            tuple((c["ordinal"],c["name"],c["type"],c["not_null"],c["default_sql"],c["pk_ordinal"])
                  for c in row["columns"]),
        )
        unique[key]=row
    return {
        "migrations":sorted(migrations),
        "add_columns":sorted(add_columns),
        "tables":[unique[k] for k in sorted(unique,key=lambda k:tuple(str(x) for x in k))],
        "indexes":sorted(indexes),
    }


TABLE_SCHEMAS = {
    "migrations": "path VARCHAR NOT NULL,migration_id VARCHAR NOT NULL,PRIMARY KEY(path,migration_id)",
    "add_columns": "path VARCHAR NOT NULL,table_name VARCHAR NOT NULL,column_name VARCHAR NOT NULL,column_definition VARCHAR NOT NULL,PRIMARY KEY(path,table_name,column_name,column_definition)",
    "schema_tables": "path VARCHAR NOT NULL,table_name VARCHAR NOT NULL,schema_sha256 VARCHAR NOT NULL,without_rowid BOOLEAN NOT NULL,column_count UINTEGER NOT NULL,PRIMARY KEY(path,table_name,schema_sha256)",
    "schema_columns": "path VARCHAR NOT NULL,table_name VARCHAR NOT NULL,schema_sha256 VARCHAR NOT NULL,ordinal UINTEGER NOT NULL,column_name VARCHAR NOT NULL,column_type VARCHAR NOT NULL,not_null BOOLEAN NOT NULL,default_sql VARCHAR,pk_ordinal UINTEGER NOT NULL,PRIMARY KEY(path,table_name,schema_sha256,ordinal)",
    "schema_indexes": "path VARCHAR NOT NULL,index_name VARCHAR NOT NULL,table_name VARCHAR NOT NULL,is_unique BOOLEAN NOT NULL,PRIMARY KEY(path,index_name,table_name,is_unique)",
}


def _digest_rows(rows):
    h=hashlib.sha256()
    for row in rows:
        h.update(json.dumps(list(row),ensure_ascii=True,separators=(",",":")).encode()+b"\n")
    return h.hexdigest()


def _file_sha256(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def _schema_sha(table):
    payload={
        "table":table["table"],
        "without_rowid":table["without_rowid"],
        "columns":table["columns"],
    }
    return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def project_sources(sources):
    migrations=set()
    add_columns=set()
    indexes=set()
    table_rows=set()
    column_rows=set()
    for path,data in sorted(sources,key=lambda x:x[0]):
        result=scan_build_source(path,data)
        migrations.update(result["migrations"])
        add_columns.update(result["add_columns"])
        indexes.update(result["indexes"])
        for table in result["tables"]:
            schema_sha=_schema_sha(table)
            table_rows.add((
                table["path"],table["table"],schema_sha,bool(table["without_rowid"]),
                len(table["columns"]),
            ))
            for column in table["columns"]:
                column_rows.add((
                    table["path"],table["table"],schema_sha,int(column["ordinal"]),
                    column["name"],column["type"],bool(column["not_null"]),
                    column["default_sql"],int(column["pk_ordinal"]),
                ))
    return {
        "migrations":sorted(migrations),
        "add_columns":sorted(add_columns),
        "schema_tables":sorted(table_rows),
        "schema_columns":sorted(column_rows),
        "schema_indexes":sorted(indexes),
    }


def publish_snapshot(sources,out,label,package_version,source_path=None):
    source=Path(__file__) if source_path is None else Path(source_path)
    extractor_sha=_file_sha256(source)
    sources=sorted((str(path),bytes(data)) for path,data in sources)
    rows=project_sources(sources)
    out=Path(out)
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    db=duckdb.connect(str(out/"schema.duckdb"))
    try:
        db.execute("SET threads=1")
        db.execute("SET memory_limit='256MB'")
        for table,ddl in TABLE_SCHEMAS.items():
            db.execute(f"CREATE TABLE {table}({ddl})")
            if rows[table]:
                qs=",".join("?" for _ in rows[table][0])
                db.executemany(f"INSERT INTO {table} VALUES ({qs})",rows[table])
            parquet=str(out/(table+".parquet"))
            db.execute(f"COPY (SELECT * FROM {table} ORDER BY ALL) TO ? (FORMAT PARQUET, COMPRESSION ZSTD)",[parquet])
            for left,right in ((table,"read_parquet(?)"),("read_parquet(?)",table)):
                n=db.execute(
                    f"SELECT count(*) FROM (SELECT * FROM {left} EXCEPT ALL SELECT * FROM {right})",
                    [parquet],
                ).fetchone()[0]
                if n:
                    raise RuntimeError(f"parquet mismatch: {table}")
        db.execute("CHECKPOINT")
    finally:
        db.close()
    digests={name:_digest_rows(value) for name,value in rows.items()}
    with duckdb.connect(str(out/"schema.duckdb"),read_only=True) as db:
        for table,expected in rows.items():
            got=db.execute(f"SELECT * FROM {table} ORDER BY ALL").fetchall()
            if got!=expected:
                raise RuntimeError(f"persistent readback mismatch: {table}")
    if _file_sha256(source)!=extractor_sha:
        raise RuntimeError("extractor changed during schema projection")
    manifest={
        "schema_version":1,
        "label":label,
        "package":"chatgpt",
        "package_version":package_version,
        "scope":"package-owned app build static DDL/migration identifiers only; no profile/account data",
        "python":sys.version.split()[0],
        "duckdb":duckdb.__version__,
        "extractor_sha256":extractor_sha,
        "input_sources":[
            {"path":path,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
            for path,data in sources
        ],
        "table_rows":{name:len(value) for name,value in rows.items()},
        "table_sha256":digests,
        "parquet_parity":"PASS",
        "manifest_is_completion_marker":True,
    }
    with (out/"manifest.json").open("x") as f:
        json.dump(manifest,f,sort_keys=True,indent=2)
    return manifest


def collect_app_build_sources(archive=Path("/usr/lib/chatgpt/resources/app.asar")):
    archive=Path(archive)
    meta=parse_asar(archive)
    out=[]
    for row in flatten_entries(meta["files"]):
        if (
            row["kind"]=="file"
            and not row["unpacked"]
            and row["path"].startswith(".vite/build/")
            and row["path"].endswith((".js",".mjs",".cjs"))
        ):
            out.append((row["path"],read_asar_entry(archive,meta,row)))
    return sorted(out)


def main():
    if len(sys.argv)!=2:
        raise SystemExit("usage: schema_static.py NEW_OUTPUT_DIRECTORY")
    version=subprocess.check_output(
        ["dpkg-query","-W","-f=$"+"{Version}","chatgpt"],text=True
    ).strip()
    print(json.dumps(
        publish_snapshot(collect_app_build_sources(),sys.argv[1],"chatgpt-linux-static-schema",version),
        sort_keys=True,
    ))


if __name__=="__main__":
    main()
