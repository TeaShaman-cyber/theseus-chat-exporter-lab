import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from web_search_static import exact_search_route_present, extract_search_adapter, publish_snapshot


class WebSearchStaticTests(unittest.TestCase):
    def test_exact_route_requires_its_own_js_literal(self):
        self.assertTrue(exact_search_route_present(b'"/conversations/search"'))
        self.assertFalse(
            exact_search_route_present(b'"prefix /conversations/search suffix"')
        )

    def test_extracts_nearest_search_mapper_and_fields(self):
        source=(
            'function W(e){return{noise:e.foo}}'
            'const unrelated=1;'
            'function W(e){return{conversationId:e.conversation_id,title:e.title}}'
            'async function q(){return (await R.safeGet("/conversations/search",'
            '{parameters:{query:{cursor:void 0,query:H}},signal:t})).items.map(W)}'
        ).encode()
        adapter,fields,query_fields=extract_search_adapter("fixture.js",source)
        self.assertEqual(adapter["endpoint"],"/conversations/search")
        self.assertEqual(adapter["transport"],"safeGet")
        self.assertEqual(adapter["mapper_name"],"W")
        self.assertFalse(adapter["maps_mapping"])
        self.assertEqual(
            fields,
            [("conversationId","e.conversation_id"),("title","e.title")],
        )
        self.assertEqual(query_fields,["cursor","query"])

    def test_records_mapping_when_adapter_keeps_it(self):
        source=(
            'function W(e){return{conversationId:e.id,mapping:e.mapping,title:e.title}}'
            'async function q(){return (await R.safeGet("/conversations/search",'
            '{parameters:{query:{query:H}}})).items.map(W)}'
        ).encode()
        adapter,fields,_=extract_search_adapter("fixture.js",source)
        self.assertTrue(adapter["maps_mapping"])
        self.assertIn(("mapping","e.mapping"),fields)

    def test_rejects_ambiguous_search_call(self):
        source=(
            'function W(e){return{conversationId:e.id,title:e.title}}'
            'async function a(){return (await R.safeGet("/conversations/search",{})).items.map(W)}'
            'async function b(){return (await R.safeGet("/conversations/search",{})).items.map(W)}'
        ).encode()
        with self.assertRaisesRegex(ValueError,"exactly one"):
            extract_search_adapter("fixture.js",source)

    def test_publish_parity_and_no_overwrite(self):
        source=(
            'function W(e){return{conversationId:e.conversation_id,title:e.title}}'
            'async function q(){return (await R.safeGet("/conversations/search",'
            '{parameters:{query:{cursor:void 0,query:H}}})).items.map(W)}'
        ).encode()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            extractor=root/"web_search_static.py"
            extractor.write_text("fixture")
            out=root/"out"
            manifest=publish_snapshot(
                [("fixture.js",source)],out,"fixture","1",source_path=extractor
            )
            self.assertEqual(manifest["parquet_parity"],"PASS")
            self.assertEqual(manifest["table_rows"]["conversation_search_adapters"],1)
            self.assertEqual(manifest["table_rows"]["conversation_search_fields"],2)
            with self.assertRaises(FileExistsError):
                publish_snapshot(
                    [("fixture.js",source)],out,"fixture","1",source_path=extractor
                )

    def test_publish_rejects_extractor_change(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            extractor=root/"web_search_static.py"
            extractor.write_text("before")
            out=root/"out"
            def mutate(*args,**kwargs):
                extractor.write_text("after")
                return {}
            with patch("web_search_static.project_sources",side_effect=mutate):
                with self.assertRaisesRegex(RuntimeError,"extractor changed"):
                    publish_snapshot([],out,"fixture","1",source_path=extractor)
            self.assertFalse((out/"manifest.json").exists())


if __name__=="__main__":
    unittest.main()
