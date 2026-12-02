import hashlib
import json
import re
import sys
from pathlib import Path

import duckdb

import semantic
import search_static


def exact_search_route_present(data):
    for _, _, raw in semantic._js_string_literals(data):
        try:
            value = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if value == "/conversations/search":
            return True
    return False


TABLE_SCHEMAS = {
    "conversation_search_adapters": (
        "path VARCHAR PRIMARY KEY,endpoint VARCHAR NOT NULL,transport VARCHAR NOT NULL,"
        "mapper_name VARCHAR NOT NULL,mapper_body_sha256 VARCHAR NOT NULL,"
        "maps_mapping BOOLEAN NOT NULL"
    ),
    "conversation_search_fields": (
        "path VARCHAR NOT NULL,output_field VARCHAR NOT NULL,input_expr VARCHAR NOT NULL,"
        "PRIMARY KEY(path,output_field)"
    ),
    "conversation_search_query_fields": (
        "path VARCHAR NOT NULL,field_name VARCHAR NOT NULL,PRIMARY KEY(path,field_name)"
    ),
}


def _file_sha256(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _logical_digest(rows):
    digest = hashlib.sha256()
    for row in rows:
        digest.update(
            json.dumps(list(row), ensure_ascii=True, separators=(",", ":")).encode()
            + b"\n"
        )
    return digest.hexdigest()


def _nearest_function_body(data, name, before):
    pattern = re.compile(
        rb"function\s+" + re.escape(name.encode("ascii")) + rb"\s*\([^)]*\)\s*\{"
    )
    candidates = [match for match in pattern.finditer(data) if match.start() < before]
    if not candidates:
        raise ValueError("search mapper definition not found before endpoint")
    match = max(candidates, key=lambda item: item.start())
    opening = match.end() - 1
    closing = search_static._matching_close(data, opening)
    return data[opening + 1 : closing], match.start()


def _return_object_fields(body):
    matches = list(re.finditer(rb"return\s*\{", body))
    if len(matches) != 1:
        raise ValueError("expected exactly one mapper return object")
    opening = matches[0].end() - 1
    closing = search_static._matching_close(body, opening)
    fields = []
    for part in search_static._split_top_level(body[opening + 1 : closing]):
        match = re.match(
            rb"\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*:\s*"
            rb"([A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)*)\s*$",
            part,
        )
        if match is None:
            raise ValueError("search mapper contains unsupported field expression")
        fields.append(
            (match.group(1).decode("ascii"), match.group(2).decode("ascii"))
        )
    result = sorted(fields)
    if not result:
        raise ValueError("search mapper returns no fields")
    return result


def _query_fields(call_window):
    match = re.search(rb"parameters\s*:\s*\{\s*query\s*:\s*\{([^{}]*)\}", call_window)
    if match is None:
        return []
    fields = []
    for part in search_static._split_top_level(match.group(1)):
        key = re.match(rb"\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*:", part)
        if key is not None:
            fields.append(key.group(1).decode("ascii"))
    return sorted(set(fields))


def extract_search_adapter(path, data):
    route_literal = b'"/conversations/search"'
    positions = [match.start() for match in re.finditer(re.escape(route_literal), data)]
    if len(positions) != 1:
        raise ValueError("expected exactly one conversations search endpoint")
    route_pos = positions[0]
    prefix = data[max(0, route_pos - 100) : route_pos]
    if b"safeGet(" not in prefix:
        raise ValueError("conversations search endpoint is not a safeGet call")

    after = data[route_pos : min(len(data), route_pos + 1600)]
    mapper_matches = list(
        re.finditer(
            rb"\)\)\.items\.map\(([A-Za-z_$][A-Za-z0-9_$]*)\)", after
        )
    )
    if len(mapper_matches) != 1:
        raise ValueError("expected exactly one conversations search result mapper")
    mapper_name = mapper_matches[0].group(1).decode("ascii")
    mapper_body, _ = _nearest_function_body(data, mapper_name, route_pos)
    fields = _return_object_fields(mapper_body)
    query_fields = _query_fields(after[: mapper_matches[0].end()])
    adapter = {
        "path": path,
        "endpoint": "/conversations/search",
        "transport": "safeGet",
        "mapper_name": mapper_name,
        "mapper_body_sha256": hashlib.sha256(mapper_body).hexdigest(),
        "maps_mapping": any(name == "mapping" for name, _ in fields),
    }
    return adapter, fields, query_fields


def project_sources(sources):
    adapters = []
    fields = []
    query_fields = []
    for path, data in sorted(sources):
        adapter, mapped, query = extract_search_adapter(path, data)
        adapters.append(
            (
                adapter["path"],
                adapter["endpoint"],
                adapter["transport"],
                adapter["mapper_name"],
                adapter["mapper_body_sha256"],
                adapter["maps_mapping"],
            )
        )
        fields.extend((path, output, expression) for output, expression in mapped)
        query_fields.extend((path, field) for field in query)
    return {
        "conversation_search_adapters": sorted(set(adapters)),
        "conversation_search_fields": sorted(set(fields)),
        "conversation_search_query_fields": sorted(set(query_fields)),
    }


def publish_snapshot(
    sources,
    out,
    label,
    package_version,
    source_path=None,
    package_identity_start=None,
):
    source = Path(__file__) if source_path is None else Path(source_path)
    extractor_sha = _file_sha256(source)
    rows = project_sources(sources)
    if _file_sha256(source) != extractor_sha:
        raise RuntimeError("extractor changed during web search projection")

    out = Path(out)
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    db = duckdb.connect(str(out / "web-search.duckdb"))
    try:
        db.execute("SET threads=1")
        db.execute("SET memory_limit='256MB'")
        for table, ddl in TABLE_SCHEMAS.items():
            db.execute(f"CREATE TABLE {table}({ddl})")
            if rows[table]:
                placeholders = ",".join("?" for _ in rows[table][0])
                db.executemany(
                    f"INSERT INTO {table} VALUES ({placeholders})", rows[table]
                )
            parquet = str(out / f"{table}.parquet")
            db.execute(
                f"COPY (SELECT * FROM {table} ORDER BY ALL) TO ? "
                "(FORMAT PARQUET, COMPRESSION ZSTD)",
                [parquet],
            )
            for left, right in ((table, "read_parquet(?)"), ("read_parquet(?)", table)):
                diff = db.execute(
                    f"SELECT count(*) FROM "
                    f"(SELECT * FROM {left} EXCEPT ALL SELECT * FROM {right})",
                    [parquet],
                ).fetchone()[0]
                if diff:
                    raise RuntimeError(f"parquet mismatch: {table}")
        db.execute("CHECKPOINT")
    finally:
        db.close()

    with duckdb.connect(str(out / "web-search.duckdb"), read_only=True) as db:
        for table, expected in rows.items():
            got = db.execute(f"SELECT * FROM {table} ORDER BY ALL").fetchall()
            if got != expected:
                raise RuntimeError(f"persistent readback mismatch: {table}")

    if _file_sha256(source) != extractor_sha:
        raise RuntimeError("extractor changed during web search projection")

    if package_identity_start is not None:
        package_end = semantic.package_identity()
        if package_end != package_identity_start:
            raise RuntimeError("package changed during web search projection")

    manifest = {
        "schema_version": 1,
        "label": label,
        "package": "chatgpt",
        "package_version": package_version,
        "scope": (
            "package-owned static conversations-search response adapter only; "
            "no user profile/database rows or live provider calls"
        ),
        "python": sys.version.split()[0],
        "duckdb": duckdb.__version__,
        "extractor_sha256": extractor_sha,
        "table_rows": {name: len(value) for name, value in rows.items()},
        "table_sha256": {
            name: _logical_digest(value) for name, value in rows.items()
        },
        "parquet_parity": "PASS",
        "manifest_is_completion_marker": True,
    }
    if package_identity_start is not None:
        manifest.update(
            {
                "package_declared_md5sums_sha256": package_identity_start[1],
                "package_path_metadata_sha256": package_identity_start[2],
            }
        )
    with (out / "manifest.json").open("x") as handle:
        json.dump(manifest, handle, sort_keys=True, indent=2)
    return manifest


def _collect_real_sources():
    archive = Path("/usr/lib/chatgpt/resources/webview.asar")
    meta = semantic.parse_asar(archive)
    sources = []
    for row in semantic.flatten_entries(meta["files"]):
        if row["kind"] != "file" or row["unpacked"]:
            continue
        if not row["path"].endswith((".js", ".mjs", ".cjs")):
            continue
        data = semantic.read_asar_entry(archive, meta, row)
        if exact_search_route_present(data):
            sources.append(("webview.asar:" + row["path"], data))
    return sorted(sources)


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: web_search_static.py NEW_OUTPUT_DIRECTORY")
    package_start = semantic.package_identity()
    sources = _collect_real_sources()
    if len(sources) != 1:
        raise RuntimeError("expected exactly one package source for conversations search")
    manifest = publish_snapshot(
        sources,
        sys.argv[1],
        "chatgpt-linux-conversations-search-adapter",
        package_start[0],
        package_identity_start=package_start,
    )
    print(json.dumps(manifest, sort_keys=True))


if __name__ == "__main__":
    main()
