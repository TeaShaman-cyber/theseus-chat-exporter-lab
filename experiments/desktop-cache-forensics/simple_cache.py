import hashlib
import struct
import zlib

INITIAL_MAGIC=0xfcfb6d1ba7725c30
FINAL_MAGIC=0xf4fa6f45970d41d8
HEADER_SIZE=24
EOF_SIZE=24
FLAG_HAS_CRC32=1
FLAG_HAS_KEY_SHA256=2

def _parse_eof(data,offset):
    if offset<0 or offset+EOF_SIZE>len(data):
        raise ValueError("truncated Simple Cache EOF")
    magic,flags,crc,stream_size,padding=struct.unpack_from("<QIIII",data,offset)
    if magic!=FINAL_MAGIC:
        raise ValueError("invalid Simple Cache EOF magic")
    return {"flags":flags,"crc":crc,"stream_size":stream_size,"padding":padding}

def _verify_crc(data,eof):
    if eof["flags"] & FLAG_HAS_CRC32:
        if (zlib.crc32(data)&0xffffffff) != eof["crc"]:
            raise ValueError("Simple Cache CRC32 mismatch")

def parse_entry(data):
    if len(data)<HEADER_SIZE+2*EOF_SIZE:
        raise ValueError("Simple Cache entry too short")
    magic,version,key_len,key_hash,padding=struct.unpack_from("<QIIII",data,0)
    if magic!=INITIAL_MAGIC:
        raise ValueError("invalid Simple Cache header magic")
    if version != 5:
        raise ValueError("unsupported Simple Cache version")
    key_start=HEADER_SIZE
    key_end=key_start+key_len
    if key_end>len(data)-2*EOF_SIZE:
        raise ValueError("invalid Simple Cache key length")
    key_bytes=data[key_start:key_end]
    key=key_bytes.decode("utf-8")
    eof0_start=len(data)-EOF_SIZE
    eof0=_parse_eof(data,eof0_start)
    key_sha_size=32 if eof0["flags"] & FLAG_HAS_KEY_SHA256 else 0
    stream0_end=eof0_start-key_sha_size
    stream0_start=stream0_end-eof0["stream_size"]
    eof1_start=stream0_start-EOF_SIZE
    if eof1_start<key_end:
        raise ValueError("invalid Simple Cache stream boundaries")
    eof1=_parse_eof(data,eof1_start)
    body=data[key_end:eof1_start]
    metadata=data[stream0_start:stream0_end]
    _verify_crc(body,eof1)
    _verify_crc(metadata,eof0)
    key_sha_status="ABSENT"
    if key_sha_size:
        expected=data[stream0_end:eof0_start]
        if hashlib.sha256(key_bytes).digest()!=expected:
            raise ValueError("Simple Cache key SHA256 mismatch")
        key_sha_status="PASS"
    url=key
    if key.startswith("1/0/") or "_dk_" in key:
        parts=key.split(" ")
        if parts:
            url=parts[-1]
    return {
        "version":version,
        "key":key,
        "url":url,
        "body":body,
        "metadata":metadata,
        "body_bytes":len(body),
        "metadata_bytes":len(metadata),
        "body_sha256":hashlib.sha256(body).hexdigest(),
        "crc32":"PASS",
        "key_sha256":key_sha_status,
    }
