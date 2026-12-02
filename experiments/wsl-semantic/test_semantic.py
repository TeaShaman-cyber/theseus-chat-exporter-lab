import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from semantic import parse_asar, read_asar_entry, flatten_entries, dependency_rows, scan_js_literals

def make_asar(path, tree, payload):
    raw=json.dumps({"files":tree},sort_keys=True,separators=(",",":")).encode()
    pad=(-len(raw)) % 4
    header_pickle=len(raw)+pad+8
    prefix=struct.pack("<IIII",4,header_pickle,header_pickle-4,len(raw))
    path.write_bytes(prefix+raw+b"\x00"*pad+payload)

class SemanticTests(unittest.TestCase):
    def test_parse_flatten_and_read_integrity(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.asar"
            content=b'{"name":"demo","version":"1","dependencies":{"b":"2","a":"1"}}'
            h=hashlib.sha256(content).hexdigest()
            tree={
              "dir":{"files":{"x.txt":{"size":3,"offset":"0"}}},
              "package.json":{"size":len(content),"offset":"3","integrity":{"algorithm":"SHA256","hash":h,"blockSize":4194304,"blocks":[h]}}
            }
            make_asar(p,tree,b"abc"+content)
            meta=parse_asar(p)
            rows=flatten_entries(meta["files"])
            self.assertEqual([r["path"] for r in rows],["dir","dir/x.txt","package.json"])
            self.assertEqual(read_asar_entry(p,meta,rows[-1]),content)

    def test_integrity_mismatch_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"x.asar"
            content=b"oops"
            tree={"a":{"size":4,"offset":"0","integrity":{"algorithm":"SHA256","hash":"0"*64}}}
            make_asar(p,tree,content)
            meta=parse_asar(p)
            with self.assertRaises(ValueError):
                read_asar_entry(p,meta,flatten_entries(meta["files"])[0])


    def test_static_literal_projection_is_bounded_and_deterministic(self):
        templ = '/conversation/' + '$' + '{id}'
        source = (
            'const a="/conversations/{conversation_id}/messages";\n'
            "const b='/global/search';\n"
            + 'const c=`' + templ + '`;\n'
            + 'const d="codex-orbit-demo";\n'
            + 'indexedDB.open("codex-orbit-demo", 1);\n'
            + 'indexedDB.open(name, 2);\n'
            + '// include_full_history mapping current_node desktop-chat-search\n'
        ).encode()
        first=scan_js_literals('fixture.js', source)
        second=scan_js_literals('fixture.js', source)
        self.assertEqual(first, second)
        self.assertEqual(first['routes'], [
            ('fixture.js',templ,1),
            ('fixture.js','/conversations/{conversation_id}/messages',1),
            ('fixture.js','/global/search',1),
        ])
        self.assertEqual(first['indexeddb_names'], [('fixture.js','codex-orbit-demo',1)])
        markers=dict((name,count) for _,name,count in first['markers'])
        self.assertEqual(markers['include_full_history'],1)
        self.assertEqual(markers['current_node'],1)
        self.assertEqual(markers['desktop-chat-search'],1)

    def test_static_literal_projection_ignores_nonliteral_indexeddb_name(self):
        result=scan_js_literals('fixture.js', b'indexedDB.open(dynamicName, 1)')
        self.assertEqual(result['indexeddb_names'], [])

    def test_publish_accepts_dependency_schema(self):
        import semantic
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out"
            with patch.object(semantic,"collect_asar",return_value=(
                [("/a.asar",10,2,8,"h",1)],
                [("/a.asar","package.json","file",2,0,False,False,None,None,None)],
                [("/a.asar","package.json","demo","1",None,None,None,False)],
                [("/a.asar","package.json","demo","dep","1","runtime")],
            )), patch.object(semantic,"collect_elf",return_value=([],[])), patch.object(semantic,"collect_static_js",return_value=([],[],[])):
                manifest=semantic.publish(out, package_version="fixture")
            self.assertEqual(manifest["table_rows"]["dependency_edges"],1)
            self.assertIn("static JS literal", manifest["scope"])
            self.assertTrue((out/"manifest.json").is_file())

    def test_publish_rejects_extractor_change(self):
        import semantic
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out"
            with patch.object(semantic,"collect_asar",return_value=([],[],[],[])),                  patch.object(semantic,"collect_elf",return_value=([],[])),                  patch.object(semantic,"collect_static_js",return_value=([],[],[])),                  patch.object(semantic,"source_sha256",side_effect=["before","after"]):
                with self.assertRaises(RuntimeError):
                    semantic.publish(out, package_version="fixture")
            self.assertFalse((out/"manifest.json").exists())

    def test_publish_rejects_extractor_source_change(self):
        import semantic
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"extractor.py"
            source.write_text("before")
            out=root/"out"
            def mutate_source():
                source.write_text("after")
                return ([],[])
            with patch.object(semantic,"collect_asar",return_value=([],[],[],[])),                  patch.object(semantic,"collect_elf",side_effect=mutate_source),                  patch.object(semantic,"collect_static_js",return_value=([],[],[])):
                with self.assertRaises(RuntimeError):
                    semantic.publish(out, source_path=source, package_version="fixture")
            self.assertFalse((out/"manifest.json").exists())

    def test_publish_rejects_package_change(self):
        import semantic
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out"
            with patch.object(semantic,"collect_asar",return_value=([],[],[],[])),                  patch.object(semantic,"collect_elf",return_value=([],[])),                  patch.object(semantic,"collect_static_js",return_value=([],[],[])),                  patch.object(semantic,"source_sha256",return_value="stable"),                  patch.object(semantic,"package_identity",side_effect=[("1","before"),("2","after")]):
                with self.assertRaisesRegex(RuntimeError,"package changed"):
                    semantic.publish(out)
            self.assertFalse((out/"manifest.json").exists())

    def test_source_check_runs_after_final_package_identity_read(self):
        import semantic
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"extractor.py"
            source.write_text("before")
            out=root/"out"
            calls=[0]
            def identity():
                calls[0]+=1
                if calls[0]==2:
                    source.write_text("after")
                return ("1","stable")
            with patch.object(semantic,"collect_asar",return_value=([],[],[],[])),                  patch.object(semantic,"collect_elf",return_value=([],[])),                  patch.object(semantic,"collect_static_js",return_value=([],[],[])),                  patch.object(semantic,"package_identity",side_effect=identity):
                with self.assertRaisesRegex(RuntimeError,"extractor changed"):
                    semantic.publish(out,source_path=source)
            self.assertEqual(calls[0],2)
            self.assertFalse((out/"manifest.json").exists())

    def test_manifest_records_package_identity_metadata_fingerprint(self):
        import semantic
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out"
            with patch.object(semantic,"collect_asar",return_value=([],[],[],[])), \
                 patch.object(semantic,"collect_elf",return_value=([],[])), \
                 patch.object(semantic,"collect_static_js",return_value=([],[],[])), \
                 patch.object(semantic,"source_sha256",return_value="stable"), \
                 patch.object(semantic,"package_identity",return_value=("1","declared","metadata")):
                manifest=semantic.publish(out)
            self.assertEqual(manifest["package_declared_md5sums_sha256"],"declared")
            self.assertEqual(manifest["package_path_metadata_sha256"],"metadata")

    def test_dependency_rows_are_sorted_and_typed(self):
        obj={"name":"demo","dependencies":{"z":"1","a":"2"},"optionalDependencies":{"b":"3"},"devDependencies":{"x":"4"}}
        self.assertEqual(
          dependency_rows("app.asar","package.json",obj),
          [("app.asar","package.json","demo","a","2","runtime"),("app.asar","package.json","demo","z","1","runtime"),("app.asar","package.json","demo","b","3","optional"),("app.asar","package.json","demo","x","4","dev")]
        )

if __name__=="__main__":
    unittest.main()
