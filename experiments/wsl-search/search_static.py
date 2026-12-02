import hashlib
import json
import re
import sys
from pathlib import Path

import duckdb

import semantic


KEY_PREFIX = re.compile(
    r"^(?:chatgpt:(?:conversation|project):|"
    r"codex:(?:project:|thread:(?:local|remote):)|client-new-thread:)$"
)
UI_SEARCH_ROUTES = {"/conversations/search", "/global/search"}

TABLE_SCHEMAS = {
    "catalog_sources": (
        "path VARCHAR PRIMARY KEY,host_kind VARCHAR NOT NULL,mapper_name VARCHAR NOT NULL,"
        "batch_include_full_history BOOLEAN NOT NULL,source_sha256 VARCHAR NOT NULL"
    ),
    "source_endpoints": (
        "path VARCHAR NOT NULL,host_kind VARCHAR NOT NULL,operation VARCHAR NOT NULL,"
        "endpoint_template VARCHAR NOT NULL,method VARCHAR,include_full_history BOOLEAN,"
        "PRIMARY KEY(path,host_kind,operation,endpoint_template)"
    ),
    "catalog_mapper_fields": (
        "path VARCHAR NOT NULL,host_kind VARCHAR NOT NULL,field_name VARCHAR NOT NULL,"
        "PRIMARY KEY(path,host_kind,field_name)"
    ),
    "search_key_prefixes": (
        "path VARCHAR NOT NULL,key_prefix VARCHAR NOT NULL,PRIMARY KEY(path,key_prefix)"
    ),
    "ui_search_routes": (
        "path VARCHAR NOT NULL,route VARCHAR NOT NULL,PRIMARY KEY(path,route)"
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


def _matching_close(data, start, opening=ord("{"), closing=ord("}")):
    if start < 0 or start >= len(data) or data[start] != opening:
        raise ValueError("invalid balanced-expression start")
    depth = 1
    quote = None
    escaped = False
    i = start + 1
    while i < len(data):
        ch = data[i]
        if quote is not None:
            if escaped:
                escaped = False
            elif ch == ord("\\"):
                escaped = True
            elif ch == quote:
                quote = None
            i += 1
            continue
        if ch in (ord("'"), ord('"'), 96):
            quote = ch
        elif ch == opening:
            depth += 1
        elif ch == closing:
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError("unterminated balanced expression")


def _function_body(data, name):
    pattern = re.compile(
        rb"function\s+" + re.escape(name.encode("ascii")) + rb"\s*\([^)]*\)\s*\{"
    )
    matches = list(pattern.finditer(data))
    if len(matches) != 1:
        raise ValueError("expected exactly one mapper function")
    opening = matches[0].end() - 1
    closing = _matching_close(data, opening)
    return data[opening + 1 : closing]


def _split_top_level(data):
    parts = []
    start = 0
    stack = []
    quote = None
    escaped = False
    pairs = {ord("("): ord(")"), ord("["): ord("]"), ord("{"): ord("}")}
    for i, ch in enumerate(data):
        if quote is not None:
            if escaped:
                escaped = False
            elif ch == ord("\\"):
                escaped = True
            elif ch == quote:
                quote = None
            continue
        if ch in (ord("'"), ord('"'), 96):
            quote = ch
        elif ch in pairs:
            stack.append(pairs[ch])
        elif stack and ch == stack[-1]:
            stack.pop()
        elif ch == ord(",") and not stack:
            parts.append(data[start:i])
            start = i + 1
    parts.append(data[start:])
    return parts


def _mapper_fields(body):
    marker = b'sourceKind:"chatgpt"'
    marker_pos = body.find(marker)
    if marker_pos < 0:
        raise ValueError("mapper lacks chatgpt sourceKind")
    opening = body.rfind(b"entry:{", 0, marker_pos)
    if opening < 0:
        raise ValueError("mapper lacks entry object")
    opening += len(b"entry:")
    closing = _matching_close(body, opening)
    fields = []
    for part in _split_top_level(body[opening + 1 : closing]):
        match = re.match(rb"\s*([A-Za-z_$][A-Za-z0-9_$]*)\s*:", part)
        if match:
            fields.append(match.group(1).decode("ascii"))
    result = sorted(set(fields))
    if "sourceKind" not in result or "threadId" not in result:
        raise ValueError("mapper entry fields are incomplete")
    return result


def _source_window(data, marker_pos, radius=10000):
    return data[max(0, marker_pos - radius) : min(len(data), marker_pos + radius)]


def _normalize_endpoint_rows(path, window):
    rows = []
    if b"/conversations/batch" in window:
        flag = re.search(rb"include_full_history\s*:\s*([^,}\s]+)", window)
        if flag is None:
            raise ValueError("batch endpoint lacks include_full_history")
        token = flag.group(1)
        if token in (b"!1", b"false"):
            include_full_history = False
        elif token in (b"!0", b"true"):
            include_full_history = True
        else:
            raise ValueError("include_full_history is dynamic")
        near = window[
            max(0, window.find(b"/conversations/batch") - 500) :
            window.find(b"/conversations/batch") + 700
        ]
        method = "POST" if re.search(rb'method\s*:\s*"POST"', near) else None
        rows.append(
            {
                "path": path,
                "host_kind": "chatgpt",
                "operation": "batch",
                "endpoint_template": "/conversations/batch",
                "method": method,
                "include_full_history": include_full_history,
            }
        )
    if re.search(rb"/conversation/\$\{[^}]+\}", window):
        rows.append(
            {
                "path": path,
                "host_kind": "chatgpt",
                "operation": "item_project_lookup",
                "endpoint_template": "/conversation/{id}",
                "method": None,
                "include_full_history": None,
            }
        )
    if re.search(rb"/conversations\?\$\{[^}]+\}", window):
        rows.append(
            {
                "path": path,
                "host_kind": "chatgpt",
                "operation": "list",
                "endpoint_template": "/conversations?{query}",
                "method": None,
                "include_full_history": None,
            }
        )
    if re.search(rb"/gizmos/\$\{[^}]+\}/conversations\?\$\{[^}]+\}", window):
        rows.append(
            {
                "path": path,
                "host_kind": "chatgpt",
                "operation": "project_list",
                "endpoint_template": "/gizmos/{project}/conversations?{query}",
                "method": None,
                "include_full_history": None,
            }
        )
    return sorted(rows, key=lambda row: (row["operation"], row["endpoint_template"]))


def extract_catalog_source(path, data):
    marker = b'hostKind:"chatgpt"'
    positions = [match.start() for match in re.finditer(re.escape(marker), data)]
    if len(positions) != 1:
        raise ValueError("expected exactly one chatgpt catalog source")
    window = _source_window(data, positions[0])
    mapper_names = {
        match.group(1).decode("ascii")
        for match in re.finditer(
            rb"\.map\(t=>([A-Za-z_$][A-Za-z0-9_$]*)\(e,", window
        )
    }
    if len(mapper_names) != 1:
        raise ValueError("expected exactly one chatgpt catalog mapper")
    mapper_name = next(iter(mapper_names))
    fields = _mapper_fields(_function_body(data, mapper_name))
    endpoints = _normalize_endpoint_rows(path, window)
    batch = [row for row in endpoints if row["operation"] == "batch"]
    if len(batch) != 1:
        raise ValueError("expected exactly one chatgpt batch endpoint")
    source = {
        "path": path,
        "host_kind": "chatgpt",
        "mapper_name": mapper_name,
        "batch_include_full_history": batch[0]["include_full_history"],
        "source_sha256": hashlib.sha256(data).hexdigest(),
    }
    return source, endpoints, fields


def extract_search_key_prefixes(path, data):
    del path
    values = set()
    for _, _, raw in semantic._js_string_literals(data):
        try:
            value = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if KEY_PREFIX.fullmatch(value):
            values.add(value)
    return sorted(values)


def extract_ui_search_routes(path, data):
    del path
    values = set()
    for _, _, raw in semantic._js_string_literals(data):
        try:
            value = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if value in UI_SEARCH_ROUTES:
            values.add(value)
    return sorted(values)


def project_sources(app_sources, worker_sources, web_sources):
    catalog_sources = []
    source_endpoints = []
    mapper_fields = []
    key_prefixes = []
    ui_routes = []

    for path, data in sorted(app_sources):
        if b'hostKind:"chatgpt"' not in data:
            continue
        source, endpoints, fields = extract_catalog_source(path, data)
        catalog_sources.append(
            (
                source["path"],
                source["host_kind"],
                source["mapper_name"],
                source["batch_include_full_history"],
                source["source_sha256"],
            )
        )
        source_endpoints.extend(
            (
                row["path"],
                row["host_kind"],
                row["operation"],
                row["endpoint_template"],
                row["method"],
                row["include_full_history"],
            )
            for row in endpoints
        )
        mapper_fields.extend((path, "chatgpt", field) for field in fields)

    for path, data in sorted(worker_sources):
        key_prefixes.extend(
            (path, prefix) for prefix in extract_search_key_prefixes(path, data)
        )

    for path, data in sorted(web_sources):
        ui_routes.extend((path, route) for route in extract_ui_search_routes(path, data))

    return {
        "catalog_sources": sorted(set(catalog_sources)),
        "source_endpoints": sorted(set(source_endpoints)),
        "catalog_mapper_fields": sorted(set(mapper_fields)),
        "search_key_prefixes": sorted(set(key_prefixes)),
        "ui_search_routes": sorted(set(ui_routes)),
    }


def publish_snapshot(
    app_sources,
    worker_sources,
    web_sources,
    out,
    label,
    package_version,
    source_path=None,
    package_identity_start=None,
):
    source = Path(__file__) if source_path is None else Path(source_path)
    extractor_sha = _file_sha256(source)
    rows = project_sources(app_sources, worker_sources, web_sources)
    if _file_sha256(source) != extractor_sha:
        raise RuntimeError("extractor changed during search projection")

    out = Path(out)
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    db = duckdb.connect(str(out / "search.duckdb"))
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

    with duckdb.connect(str(out / "search.duckdb"), read_only=True) as db:
        for table, expected in rows.items():
            got = db.execute(f"SELECT * FROM {table} ORDER BY ALL").fetchall()
            if got != expected:
                raise RuntimeError(f"persistent readback mismatch: {table}")

    if _file_sha256(source) != extractor_sha:
        raise RuntimeError("extractor changed during search projection")

    package_end = None
    if package_identity_start is not None:
        package_end = semantic.package_identity()
        if package_end != package_identity_start:
            raise RuntimeError("package changed during search projection")

    manifest = {
        "schema_version": 1,
        "label": label,
        "package": "chatgpt",
        "package_version": package_version,
        "scope": (
            "package-owned static search/catalog wiring only; "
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
    app_path = Path("/usr/lib/chatgpt/resources/app.asar")
    web_path = Path("/usr/lib/chatgpt/resources/webview.asar")
    app_meta = semantic.parse_asar(app_path)
    web_meta = semantic.parse_asar(web_path)

    app_sources = []
    worker_sources = []
    web_sources = []

    for row in semantic.flatten_entries(app_meta["files"]):
        if row["kind"] != "file" or row["unpacked"]:
            continue
        if not row["path"].endswith((".js", ".mjs", ".cjs")):
            continue
        data = semantic.read_asar_entry(app_path, app_meta, row)
        path = "app.asar:" + row["path"]
        if b'hostKind:"chatgpt"' in data:
            app_sources.append((path, data))
        if any(
            marker in data
            for marker in (
                b"chatgpt:conversation:",
                b"codex:thread:local:",
                b"codex:thread:remote:",
            )
        ):
            worker_sources.append((path, data))

    for row in semantic.flatten_entries(web_meta["files"]):
        if row["kind"] != "file" or row["unpacked"]:
            continue
        if not row["path"].endswith((".js", ".mjs", ".cjs")):
            continue
        data = semantic.read_asar_entry(web_path, web_meta, row)
        if b"/conversations/search" in data or b"/global/search" in data:
            web_sources.append(("webview.asar:" + row["path"], data))

    return app_sources, worker_sources, web_sources


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: search_static.py NEW_OUTPUT_DIRECTORY")
    package_start = semantic.package_identity()
    app_sources, worker_sources, web_sources = _collect_real_sources()
    manifest = publish_snapshot(
        app_sources,
        worker_sources,
        web_sources,
        sys.argv[1],
        "chatgpt-linux-static-search-wiring",
        package_start[0],
        package_identity_start=package_start,
    )
    print(json.dumps(manifest, sort_keys=True))


if __name__ == "__main__":
    main()
