import hashlib
import json
import os
import pathlib
import re
import tempfile
import urllib.parse
import zipfile

import brotli

from simple_cache import parse_entry

MAX_CACHE_ENTRY_BYTES = 16 * 1024 * 1024
MAX_DECODED_BYTES = 64 * 1024 * 1024
_CONVERSATION_PATH = re.compile(r"^/backend-api/conversations/([0-9a-fA-F-]{36})$")


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _reject_duplicate_pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def _strict_json(data):
    try:
        text = data.decode("utf-8", errors="strict")
        obj = json.loads(
            text,
            object_pairs_hook=_reject_duplicate_pairs,
            parse_constant=lambda value: (_ for _ in ()).throw(
                ValueError(f"nonstandard JSON constant: {value}")
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError("invalid cached conversation JSON") from exc
    if not isinstance(obj, dict):
        raise ValueError("cached conversation must be a JSON object")
    return obj


def _brotli_decompress_bounded(data):
    decoder = brotli.Decompressor()
    chunks = []
    total = 0
    step = 64 * 1024
    for pos in range(0, len(data), step):
        out = decoder.process(data[pos : pos + step])
        if out:
            total += len(out)
            if total > MAX_DECODED_BYTES:
                raise ValueError("decoded conversation exceeds size limit")
            chunks.append(out)
    if hasattr(decoder, "is_finished") and not decoder.is_finished():
        raise ValueError("truncated Brotli body")
    return b"".join(chunks)


def _validate_cache_entry(raw):
    if len(raw) > MAX_CACHE_ENTRY_BYTES:
        raise ValueError("cache entry exceeds size limit")
    entry = parse_entry(raw)
    parsed = urllib.parse.urlsplit(entry["url"])
    if (
        parsed.scheme != "https"
        or parsed.hostname != "chatgpt.com"
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port is not None
        or parsed.fragment
    ):
        raise ValueError("unsupported cache origin")
    match = _CONVERSATION_PATH.fullmatch(parsed.path)
    if not match:
        raise ValueError("cache entry is not a single-conversation response")
    metadata = entry["metadata"].lower()
    if b"content-type:application/json" not in metadata:
        raise ValueError("cache entry is not JSON")
    if b"content-encoding:br" not in metadata:
        raise ValueError("cache entry is not Brotli encoded")
    decoded = _brotli_decompress_bounded(entry["body"])
    obj = _strict_json(decoded)
    conversation_id = obj.get("conversation_id")
    if not isinstance(conversation_id, str) or not conversation_id:
        raise ValueError("cached conversation identity missing")
    if conversation_id.lower() != match.group(1).lower():
        raise ValueError("cache URL/payload conversation identity mismatch")
    messages = obj.get("messages")
    page_info = obj.get("page_info")
    if not isinstance(messages, list):
        raise ValueError("cached conversation messages must be a list")
    if not isinstance(page_info, dict):
        raise ValueError("cached conversation page_info must be an object")
    for value in (page_info.get("has_previous_page"), page_info.get("has_next_page")):
        if value is not None and not isinstance(value, bool):
            raise ValueError("cached conversation page flags must be booleans")
    return entry, parsed, obj, decoded


def _zip_info(name):
    info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_STORED
    info.external_attr = 0o600 << 16
    return info


def build_artifact(source, output):
    source = pathlib.Path(source)
    output = pathlib.Path(output)
    if output.exists():
        raise FileExistsError(output)
    raw = source.read_bytes()
    entry, parsed, obj, decoded = _validate_cache_entry(raw)
    conversation_id = obj["conversation_id"]
    query_keys = sorted(urllib.parse.parse_qs(parsed.query, keep_blank_values=True).keys())

    members = (
        ("source/simple-cache-entry.bin", raw),
        ("optional/conversation-http-cache.bin", decoded),
    )
    files = [
        {"name": name, "bytes": len(data), "sha256": _sha256(data)}
        for name, data in members
    ]
    manifest = {
        "schema": "theseus.session-search.http-cache-observation.v1",
        "source_adapter": "chat-exporter-http-cache",
        "source_export_sha256": _sha256(raw),
        "source_export_bytes": len(raw),
        "source_conversation_id": conversation_id,
        "capture_scope": "PARTIAL_LOCAL_HTTP_CACHE",
        "source_cache_key_sha256": _sha256(entry["key"].encode("utf-8")),
        "source_cache_url_sha256": _sha256(entry["url"].encode("utf-8")),
        "compressed_body_sha256": _sha256(entry["body"]),
        "decoded_body_sha256": _sha256(decoded),
        "source_query_keys": query_keys,
        "files": files,
    }
    manifest_bytes = json.dumps(
        manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")

    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{output.name}.", suffix=".tmp", dir=output.parent)
    os.close(fd)
    temp = pathlib.Path(temp_name)
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_STORED) as zf:
            for name, data in members:
                zf.writestr(_zip_info(name), data)
            # Completion marker is deliberately written last.
            zf.writestr(_zip_info("manifest.json"), manifest_bytes)
        try:
            os.link(temp, output)
        except FileExistsError:
            raise FileExistsError(output)
    finally:
        try:
            temp.unlink()
        except FileNotFoundError:
            pass
    return manifest


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(description="Build an offline portable artifact from one saved ChatGPT Simple Cache entry.")
    parser.add_argument("source", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    args = parser.parse_args(argv)
    manifest = build_artifact(args.source, args.output)
    print(
        json.dumps(
            {
                "schema": manifest["schema"],
                "source_export_sha256": manifest["source_export_sha256"],
                "capture_scope": manifest["capture_scope"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
