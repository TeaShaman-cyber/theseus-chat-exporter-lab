import hashlib
import json
import struct
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path
import brotli
from cache_artifact import build_artifact, MAX_CACHE_ENTRY_BYTES, MAX_DECODED_BYTES
from simple_cache import INITIAL_MAGIC, FINAL_MAGIC

def eof(data,stream_size=0,key_sha=False):
    flags=1 | (2 if key_sha else 0)
    return struct.pack('<QIIII',FINAL_MAGIC,flags,zlib.crc32(data)&0xffffffff,stream_size,0)

def cache_entry(url,json_bytes,encoding='br'):
    body=brotli.compress(json_bytes) if encoding=='br' else json_bytes
    key=('1/0/_dk_https://chatgpt.com https://chatgpt.com '+url).encode()
    header=struct.pack('<QIIII',INITIAL_MAGIC,5,len(key),123,0)
    metadata=('HTTP/1.1 200 OK\x00content-type:application/json\x00content-encoding:'+encoding+'\x00').encode()
    keysha=hashlib.sha256(key).digest()
    return header+key+body+eof(body)+metadata+keysha+eof(metadata,len(metadata),True)

def payload(cid='11111111-1111-4111-8111-111111111111'):
    return json.dumps({
      'conversation_id':cid,
      'title':'Synthetic',
      'messages':[{
        'id':'m1','author':{'role':'user'},
        'content':{'content_type':'text','parts':['hello']},
        'create_time':1.0,
      }],
      'page_info':{'has_previous_page':True,'has_next_page':False,'start_cursor':'s','end_cursor':'e'},
    },sort_keys=True,separators=(',',':')).encode()

class CacheArtifactTests(unittest.TestCase):
    def test_build_is_deterministic_and_preserves_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); cid='11111111-1111-4111-8111-111111111111'
            raw=cache_entry('https://chatgpt.com/backend-api/conversations/'+cid+'?num_turns=10&include_has_versions=true',payload(cid))
            src=root/'entry_0'; src.write_bytes(raw)
            a=root/'a.zip'; b=root/'b.zip'
            ma=build_artifact(src,a); mb=build_artifact(src,b)
            self.assertEqual(a.read_bytes(),b.read_bytes())
            self.assertEqual(ma['source_export_sha256'],hashlib.sha256(raw).hexdigest())
            self.assertEqual(ma['source_conversation_id'],cid)
            self.assertEqual(ma['capture_scope'],'PARTIAL_LOCAL_HTTP_CACHE')
            with zipfile.ZipFile(a) as z:
                self.assertEqual(z.read('source/simple-cache-entry.bin'),raw)
                obj=json.loads(z.read('optional/conversation-http-cache.bin'))
                self.assertEqual(obj['conversation_id'],cid)

    def test_identity_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            raw=cache_entry('https://chatgpt.com/backend-api/conversations/11111111-1111-4111-8111-111111111111',payload('22222222-2222-4222-8222-222222222222'))
            src=root/'entry_0';src.write_bytes(raw)
            with self.assertRaises(ValueError): build_artifact(src,root/'out.zip')

    def test_wrong_encoding_and_duplicate_json_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);cid='11111111-1111-4111-8111-111111111111'
            src=root/'plain_0';src.write_bytes(cache_entry('https://chatgpt.com/backend-api/conversations/'+cid,payload(cid),encoding='identity'))
            with self.assertRaises(ValueError): build_artifact(src,root/'plain.zip')
            duplicate=(b'{"conversation_id":"'+cid.encode()+b'","conversation_id":"'+cid.encode()+b'","messages":[],"page_info":{}}')
            src2=root/'dup_0';src2.write_bytes(cache_entry('https://chatgpt.com/backend-api/conversations/'+cid,duplicate))
            with self.assertRaises(ValueError): build_artifact(src2,root/'dup.zip')

    def test_output_must_be_new(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);cid='11111111-1111-4111-8111-111111111111'
            src=root/'entry_0';src.write_bytes(cache_entry('https://chatgpt.com/backend-api/conversations/'+cid,payload(cid)))
            out=root/'out.zip';out.write_bytes(b'existing')
            with self.assertRaises(FileExistsError): build_artifact(src,out)

    def test_resource_limits(self):
        self.assertGreaterEqual(MAX_CACHE_ENTRY_BYTES,1024*1024)
        self.assertGreater(MAX_DECODED_BYTES,MAX_CACHE_ENTRY_BYTES)

if __name__=='__main__': unittest.main()
