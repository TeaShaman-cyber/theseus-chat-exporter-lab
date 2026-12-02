import struct
from pathlib import Path

BLOCK_SIZE=32768
HEADER_SIZE=7
DATABASE_NAME_PREFIX=bytes([0,0,0,0,201])

def crc32c(data):
    crc=0xffffffff
    poly=0x82f63b78
    for b in data:
        crc ^= b
        for _ in range(8):
            crc=(crc >> 1) ^ (poly if crc & 1 else 0)
    return crc ^ 0xffffffff

def mask_crc32c(crc):
    return (((crc >> 15) | ((crc << 17) & 0xffffffff)) + 0xa282ead8) & 0xffffffff

def decode_varint(data,pos):
    value=0
    shift=0
    for _ in range(10):
        if pos>=len(data):
            raise ValueError("truncated varint")
        b=data[pos]
        pos+=1
        value |= (b & 0x7f) << shift
        if not (b & 0x80):
            return value,pos
        shift += 7
    raise ValueError("varint too long")

def _take_length_prefixed(data,pos):
    n,pos=decode_varint(data,pos)
    end=pos+n
    if end>len(data):
        raise ValueError("truncated length-prefixed field")
    return data[pos:end],end

def parse_write_batch(data):
    if len(data)<12:
        raise ValueError("truncated WriteBatch header")
    sequence,count=struct.unpack_from("<QI",data,0)
    pos=12
    ops=[]
    for _ in range(count):
        if pos>=len(data):
            raise ValueError("truncated WriteBatch entry")
        tag=data[pos]; pos+=1
        key,pos=_take_length_prefixed(data,pos)
        if tag==1:
            value,pos=_take_length_prefixed(data,pos)
            ops.append((1,key,value))
        elif tag==0:
            ops.append((0,key,None))
        else:
            raise ValueError("unknown WriteBatch tag")
    if pos!=len(data):
        raise ValueError("trailing bytes in WriteBatch")
    return ops

def _decode_string_with_length(data,pos):
    units,pos=decode_varint(data,pos)
    n=units*2
    end=pos+n
    if end>len(data):
        raise ValueError("truncated UTF-16BE string")
    return data[pos:end].decode("utf-16-be"),end

def decode_key_prefix(key):
    if not key:
        raise ValueError("empty IndexedDB key")
    first=key[0]
    db_len=((first >> 5) & 7)+1
    store_len=((first >> 2) & 7)+1
    index_len=(first & 3)+1
    end=1+db_len+store_len+index_len
    if end>len(key):
        raise ValueError("truncated IndexedDB KeyPrefix")
    pos=1
    db_id=int.from_bytes(key[pos:pos+db_len],"little"); pos+=db_len
    store_id=int.from_bytes(key[pos:pos+store_len],"little"); pos+=store_len
    index_id=int.from_bytes(key[pos:pos+index_len],"little"); pos+=index_len
    return db_id,store_id,index_id,pos

def decode_object_store_name_key(key):
    try:
        db_id,store_id,index_id,pos=decode_key_prefix(key)
    except ValueError:
        return None
    if db_id<=0 or store_id!=0 or index_id!=0 or pos>=len(key) or key[pos]!=50:
        return None
    pos+=1
    try:
        object_store_id,pos=decode_varint(key,pos)
    except ValueError:
        return None
    if pos>=len(key) or key[pos]!=0 or pos+1!=len(key):
        return None
    return db_id,object_store_id

def decode_utf16be_value(value):
    if len(value)%2:
        raise ValueError("odd UTF-16BE metadata value")
    return value.decode("utf-16-be")

def decode_database_name_key(key):
    if len(key)<5 or key[:5] != DATABASE_NAME_PREFIX:
        return None
    pos=5
    origin,pos=_decode_string_with_length(key,pos)
    name,pos=_decode_string_with_length(key,pos)
    if pos!=len(key):
        raise ValueError("trailing bytes in DatabaseNameKey")
    return origin,name

def iter_leveldb_log_records(data):
    pos=0
    fragmented=None
    while pos < len(data):
        block_off=pos % BLOCK_SIZE
        remaining=BLOCK_SIZE-block_off
        if remaining < HEADER_SIZE:
            pos += remaining
            continue
        if pos+HEADER_SIZE>len(data):
            break
        checksum,length,record_type=struct.unpack_from("<IHB",data,pos)
        pos += HEADER_SIZE
        if length==0 and record_type==0:
            skip=BLOCK_SIZE-(pos % BLOCK_SIZE)
            pos += skip if skip!=BLOCK_SIZE else 0
            fragmented=None
            continue
        end=pos+length
        if end>len(data) or length>BLOCK_SIZE-HEADER_SIZE:
            raise ValueError("invalid physical record length")
        payload=data[pos:end]
        pos=end
        expected=mask_crc32c(crc32c(bytes([record_type])+payload))
        if checksum != expected:
            raise ValueError("LevelDB physical record CRC32C mismatch")
        if record_type==1:
            if fragmented is not None:
                raise ValueError("FULL record during fragmented record")
            yield payload
        elif record_type==2:
            fragmented=bytearray(payload)
        elif record_type==3:
            if fragmented is None:
                raise ValueError("MIDDLE without FIRST")
            fragmented.extend(payload)
        elif record_type==4:
            if fragmented is None:
                raise ValueError("LAST without FIRST")
            fragmented.extend(payload)
            yield bytes(fragmented)
            fragmented=None
        else:
            raise ValueError("unknown LevelDB physical record type")
    if fragmented is not None:
        raise ValueError("truncated fragmented record")

def database_names_from_log(path):
    state={}
    logical_records=0
    operations=0
    for record in iter_leveldb_log_records(Path(path).read_bytes()):
        logical_records += 1
        for tag,key,value in parse_write_batch(record):
            operations += 1
            if tag==1:
                state[key]=value
            else:
                state.pop(key,None)
    names=[]
    db_names_by_id={}
    for key,value in state.items():
        decoded=decode_database_name_key(key)
        if decoded is not None:
            names.append(decoded)
            if value:
                db_names_by_id[int.from_bytes(value,"little")]=decoded[1]
    stores=[]
    for key,value in state.items():
        decoded=decode_object_store_name_key(key)
        if decoded is None:
            continue
        db_id,store_id=decoded
        stores.append((db_names_by_id.get(db_id),db_id,store_id,decode_utf16be_value(value)))
    return {
        "logical_records":logical_records,
        "operations":operations,
        "live_keys":len(state),
        "database_names":sorted(names),
        "object_stores":sorted(stores,key=lambda row:(row[0] or "",row[2],row[3])),
        "checksum_verification":"PASS",
    }
