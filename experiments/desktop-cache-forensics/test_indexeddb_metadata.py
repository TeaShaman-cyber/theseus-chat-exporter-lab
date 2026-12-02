import struct
import unittest
from indexeddb_metadata import decode_varint, parse_write_batch, decode_database_name_key, decode_object_store_name_key, decode_utf16be_value, crc32c, mask_crc32c, iter_leveldb_log_records

def varint(n):
    out=bytearray()
    while True:
        b=n & 0x7f; n >>= 7
        if n: out.append(b|0x80)
        else: out.append(b); return bytes(out)

def s16(value):
    return varint(len(value))+value.encode('utf-16-be')

class IndexedDBMetadataTests(unittest.TestCase):

    def test_crc32c_known_vector(self):
        self.assertEqual(crc32c(b'123456789'),0xe3069283)

    def test_physical_record_checksum_is_verified(self):
        payload=b'hello'
        record_type=1
        checksum=mask_crc32c(crc32c(bytes([record_type])+payload))
        log=struct.pack('<IHB',checksum,len(payload),record_type)+payload
        self.assertEqual(list(iter_leveldb_log_records(log)),[payload])
        corrupted=bytearray(log);corrupted[-1] ^= 1
        with self.assertRaises(ValueError):
            list(iter_leveldb_log_records(bytes(corrupted)))

    def test_varint(self):
        self.assertEqual(decode_varint(b'\xac\x02',0),(300,2))

    def test_write_batch_and_database_name_metadata(self):
        key=b'\x00\x00\x00\x00\xc9'+s16('app://')+s16('demo-db')
        value=struct.pack('<Q',7)
        body=struct.pack('<QI',12,1)+b'\x01'+varint(len(key))+key+varint(len(value))+value
        ops=parse_write_batch(body)
        self.assertEqual(ops,[(1,key,value)])
        self.assertEqual(decode_database_name_key(key),('app://','demo-db'))


    def test_object_store_name_metadata_key(self):
        key=bytes([0,7,0,0,50])+varint(9)+bytes([0])
        self.assertEqual(decode_object_store_name_key(key),(7,9))
        self.assertEqual(decode_utf16be_value('responses'.encode('utf-16-be')),'responses')

    def test_non_object_store_metadata_key_is_ignored(self):
        self.assertIsNone(decode_object_store_name_key(bytes([0,7,0,0,51,9,0])))

    def test_non_metadata_key_is_ignored(self):
        self.assertIsNone(decode_database_name_key(b'\x00\x00\x00\x00\x01'))

    def test_truncated_batch_rejected(self):
        with self.assertRaises(ValueError):
            parse_write_batch(b'\x00'*11)

if __name__=='__main__': unittest.main()
