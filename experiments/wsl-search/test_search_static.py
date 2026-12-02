import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from search_static import (
    extract_catalog_source,
    extract_search_key_prefixes,
    extract_ui_search_routes,
    publish_snapshot,
)


class SearchStaticTests(unittest.TestCase):
    def test_extracts_chatgpt_metadata_source_and_mapper_fields(self):
        dollar="$"
        tick=chr(96)
        source=(
            'function M(e,t){return{id:t.id,updatedAt:1,entry:{'
            'hostId:e,threadId:t.id,displayTitle:t.title,sourceKind:"chatgpt",'
            'projectId:t.project_id,asyncStatus:t.async_status}}}'
            'const s={id:e,hostKind:"chatgpt",listPage:async()=>{'
            'let q="x";return f('+tick+'/conversations?'+dollar+'{q}'+tick+')},'
            'readItems:async r=>f("/conversations/batch",{method:"POST",'
            'body:{conversation_ids:r,include_full_history:!1}}),'
            'readProjectId:async e=>f('+tick+'/conversation/'+dollar+'{encodeURIComponent(e)}'+tick+'),'
            'readItem:async(e,t)=>(await r([e],t))[0]};'
            'items.map(t=>M(e,t));'
        ).encode()
        row,endpoints,fields=extract_catalog_source("fixture.js",source)
        self.assertEqual(row["host_kind"],"chatgpt")
        self.assertEqual(row["mapper_name"],"M")
        self.assertFalse(row["batch_include_full_history"])
        self.assertEqual(
            [x["operation"] for x in endpoints],
            ["batch","item_project_lookup","list"],
        )
        self.assertEqual(
            [x["endpoint_template"] for x in endpoints],
            ["/conversations/batch","/conversation/{id}","/conversations?{query}"],
        )
        self.assertEqual(
            fields,
            ["asyncStatus","displayTitle","hostId","projectId","sourceKind","threadId"],
        )

    def test_rejects_dynamic_batch_history_flag(self):
        dollar="$"
        tick=chr(96)
        source=(
            'function M(e,t){return{entry:{hostId:e,threadId:t.id,sourceKind:"chatgpt"}}}'
            'const s={id:e,hostKind:"chatgpt",listPage:async()=>f('+tick+'/conversations?'+dollar+'{q}'+tick+'),'
            'readItems:async r=>f("/conversations/batch",{body:{include_full_history:flag}})};'
            'items.map(t=>M(e,t));'
        ).encode()
        with self.assertRaisesRegex(ValueError,"include_full_history"):
            extract_catalog_source("fixture.js",source)

    def test_search_key_prefixes_are_bounded(self):
        data=(
            b'"chatgpt:conversation:" "chatgpt:project:" '
            b'"codex:thread:local:" "codex:thread:remote:" "codex:project:" '
            b'"client-new-thread:" "unrelated:thing:"'
        )
        self.assertEqual(
            extract_search_key_prefixes("worker.js",data),
            [
                "chatgpt:conversation:",
                "chatgpt:project:",
                "client-new-thread:",
                "codex:project:",
                "codex:thread:local:",
                "codex:thread:remote:",
            ],
        )

    def test_ui_routes_only_accept_exact_search_routes(self):
        data=b'"/conversations/search" "/global/search" "/conversations" "/global/searching"'
        self.assertEqual(
            extract_ui_search_routes("web.js",data),
            ["/conversations/search","/global/search"],
        )

    def test_publish_parity_and_no_overwrite(self):
        dollar="$"
        tick=chr(96)
        source=(
            'function M(e,t){return{entry:{hostId:e,threadId:t.id,sourceKind:"chatgpt"}}}'
            'const s={id:e,hostKind:"chatgpt",listPage:async()=>f('+tick+'/conversations?'+dollar+'{q}'+tick+'),'
            'readItems:async r=>f("/conversations/batch",{body:{include_full_history:!1}})};'
            'items.map(t=>M(e,t));'
        ).encode()
        worker=b'"chatgpt:conversation:" "codex:thread:local:"'
        web=b'"/conversations/search"'
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            extractor=root/"search_static.py"
            extractor.write_text("fixture")
            out=root/"out"
            manifest=publish_snapshot(
                [("app.js",source)],[("worker.js",worker)],[("web.js",web)],
                out,"fixture","1",source_path=extractor,
            )
            self.assertEqual(manifest["parquet_parity"],"PASS")
            self.assertEqual(manifest["table_rows"]["catalog_sources"],1)
            self.assertEqual(manifest["table_rows"]["catalog_mapper_fields"],3)
            with self.assertRaises(FileExistsError):
                publish_snapshot(
                    [("app.js",source)],[("worker.js",worker)],[("web.js",web)],
                    out,"fixture","1",source_path=extractor,
                )

    def test_publish_rejects_extractor_change(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            extractor=root/"search_static.py"
            extractor.write_text("before")
            out=root/"out"
            def mutate(*args,**kwargs):
                extractor.write_text("after")
                return [],[],[]
            with patch("search_static.project_sources",side_effect=mutate):
                with self.assertRaisesRegex(RuntimeError,"extractor changed"):
                    publish_snapshot([],[],[],out,"fixture","1",source_path=extractor)
            self.assertFalse((out/"manifest.json").exists())


if __name__=="__main__":
    unittest.main()
