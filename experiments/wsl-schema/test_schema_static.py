import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from schema_static import scan_build_source, publish_snapshot


class SchemaStaticTests(unittest.TestCase):
    def test_extracts_validated_table_columns_migration_and_add_column_calls(self):
        tick=chr(96)
        src = ("""
function Z(a,b,c){return{kind:"addColumnIfMissing",table:a,column:b,columnDefinition:c}}
const m={id:"20261117234500_create_catalog_history_coverage",operations:[
 Z("local_thread_catalog","chatgpt_async_status","INTEGER"),
 {kind:"exec",sql:""" + tick + """CREATE TABLE IF NOT EXISTS local_thread_catalog_history_coverage (
 host_id TEXT NOT NULL, scope TEXT NOT NULL, cursor TEXT, complete INTEGER NOT NULL DEFAULT 0,
 PRIMARY KEY (host_id, scope)
 ) WITHOUT ROWID;""" + tick + """}
]};
""").encode()
        result=scan_build_source("fixture.js",src)
        self.assertEqual(result["migrations"],[
            ("fixture.js","20261117234500_create_catalog_history_coverage")
        ])
        self.assertEqual(result["add_columns"],[
            ("fixture.js","local_thread_catalog","chatgpt_async_status","INTEGER")
        ])
        versions=result["tables"]
        self.assertEqual(len(versions),1)
        self.assertEqual(versions[0]["table"],"local_thread_catalog_history_coverage")
        self.assertEqual([c["name"] for c in versions[0]["columns"]],
                         ["host_id","scope","cursor","complete"])
        self.assertEqual([c["name"] for c in versions[0]["columns"] if c["pk_ordinal"]],
                         ["host_id","scope"])
        self.assertTrue(versions[0]["without_rowid"])

    def test_ignores_dynamic_helper_args_and_english_update_text(self):
        src=b"""
function Q(a,b,c){return{kind:"addColumnIfMissing",table:a,column:b,columnDefinition:c}}
Q(tableName,"x","TEXT");
const prose="update the state and create table examples later";
"""
        result=scan_build_source("fixture.js",src)
        self.assertEqual(result["add_columns"],[])
        self.assertEqual(result["tables"],[])
        self.assertEqual(result["indexes"],[])

    def test_extracts_index_relation_without_treating_prose_as_sql(self):
        tick=chr(96)
        src=("const x="+tick+"""CREATE INDEX IF NOT EXISTS local_thread_catalog_updated_idx
        ON local_thread_catalog (host_id, source_recency_at DESC, thread_id)
        WHERE missing_candidate = 0;"""+tick+";").encode()
        result=scan_build_source("fixture.js",src)
        self.assertEqual(result["indexes"],[
            ("fixture.js","local_thread_catalog_updated_idx","local_thread_catalog",False)
        ])

    def test_publish_snapshot_parity_and_no_overwrite(self):
        tick=chr(96)
        src=("const x="+tick+"CREATE TABLE t(id TEXT PRIMARY KEY, value INTEGER);"+tick+";").encode()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"schema_static.py"
            source.write_text("fixture")
            out=root/"out"
            manifest=publish_snapshot([("fixture.js",src)],out,"fixture","1",source_path=source)
            self.assertEqual(manifest["table_rows"]["schema_tables"],1)
            self.assertEqual(manifest["table_rows"]["schema_columns"],2)
            self.assertEqual(manifest["parquet_parity"],"PASS")
            self.assertTrue((out/"manifest.json").is_file())
            with self.assertRaises(FileExistsError):
                publish_snapshot([("fixture.js",src)],out,"fixture","1",source_path=source)

    def test_publish_rejects_extractor_change(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"schema_static.py"
            source.write_text("before")
            out=root/"out"
            def mutate(path,data):
                source.write_text("after")
                return {"migrations":[],"add_columns":[],"tables":[],"indexes":[]}
            with patch("schema_static.scan_build_source",side_effect=mutate):
                with self.assertRaises(RuntimeError):
                    publish_snapshot([("fixture.js",b"")],out,"fixture","1",source_path=source)
            self.assertFalse((out/"manifest.json").exists())

    def test_is_deterministic(self):
        tick=chr(96)
        src=("const x="+tick+"CREATE TABLE t(id TEXT PRIMARY KEY, value INTEGER);"+tick+";").encode()
        self.assertEqual(scan_build_source("x.js",src),scan_build_source("x.js",src))


if __name__=="__main__":
    unittest.main()
