import hashlib
import struct
import unittest
import zlib
from simple_cache import parse_entry, INITIAL_MAGIC, FINAL_MAGIC

def eof(data,stream_size=0,key_sha=False):
    flags=1 | (2 if key_sha else 0)
    return struct.pack('<QIIII',FINAL_MAGIC,flags,zlib.crc32(data)&0xffffffff,stream_size,0)

def entry(key,body,meta=b'headers'):
    keyb=key.encode()
    header=struct.pack('<QIIII',INITIAL_MAGIC,5,len(keyb),123,0)
    stream1=body+eof(body)
    keysha=hashlib.sha256(keyb).digest()
    stream0=meta+keysha+eof(meta,len(meta),True)
    return header+keyb+stream1+stream0

class SimpleCacheTests(unittest.TestCase):
    def test_parse_partitioned_entry(self):
        key='1/0/_dk_https://chatgpt.com https://chatgpt.com https://chatgpt.com/backend-api/conversations/abc/messages'
        body=b'{"messages":[]}'
        x=parse_entry(entry(key,body))
        self.assertEqual(x['key'],key)
        self.assertEqual(x['url'],'https://chatgpt.com/backend-api/conversations/abc/messages')
        self.assertEqual(x['body'],body)
        self.assertEqual(x['body_sha256'],hashlib.sha256(body).hexdigest())
        self.assertEqual(x['crc32'],'PASS')
        self.assertEqual(x['key_sha256'],'PASS')

    def test_corrupt_body_rejected(self):
        data=bytearray(entry('https://x.test/a',b'hello'))
        body_start=24+len('https://x.test/a')
        data[body_start] ^= 1
        with self.assertRaises(ValueError): parse_entry(bytes(data))


    def test_unknown_version_rejected(self):
        key='https://x.test/a'
        data=bytearray(entry(key,b'hello'))
        data[8:12]=struct.pack('<I',6)
        with self.assertRaises(ValueError):
            parse_entry(bytes(data))

    def test_bad_magic_rejected(self):
        with self.assertRaises(ValueError): parse_entry(b'x'*100)

if __name__=='__main__': unittest.main()
