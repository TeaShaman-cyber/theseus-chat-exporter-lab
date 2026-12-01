"""Integration controls against the actual Go SSA exporter, not handcrafted graph rows."""
import json
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent

class SonarGraphTest(unittest.TestCase):
    def test_rule_controls(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/"go.mod").write_text("module fixture\n\ngo 1.27.3\n")
            (root/"fixture.go").write_text((HERE/"fixtures/sonar_graph.go.txt").read_text())
            out=root/"out"
            subprocess.run(["go","run","-mod=readonly",".",str(root),str(out)],cwd=HERE,check=True)
            db=out/"fixture.duckdb"
            sql="\n".join(f"CREATE TABLE {name} AS SELECT * FROM read_csv_auto('{out/name}.csv',header=true);" for name in ("calls","defuse","instructions","cfg","functions"))
            sql += "\nCREATE VIEW static_reach AS SELECT id root,id node FROM functions; CREATE VIEW global_risk AS SELECT *,0.0 crap FROM functions;\n"
            subprocess.run(["duckdb","-bail",str(db)],input=sql+(HERE/"sonar_rules.sql").read_text(),text=True,check=True,stdout=subprocess.DEVNULL)
            def q(s):
                return json.loads(subprocess.check_output(["duckdb","-readonly","-json",str(db),"-c",s],text=True))
            self.assertEqual(q("SELECT function_id FROM sonar_stat_rename"),[{"function_id":"fixture.checkedRename"}])
            self.assertEqual(q("SELECT function_id FROM sonar_fixed_tmp_write"),[{"function_id":"fixture.temporary"}])
            self.assertEqual(q("SELECT function_id,status FROM sonar_http_audit ORDER BY function_id"),[
                {"function_id":"fixture.closeConditional","status":"CLOSE_EVIDENCE"},
                {"function_id":"fixture.closeGood","status":"CLOSE_EVIDENCE"},
                {"function_id":"fixture.closeMissing","status":"REVIEW_UNMATCHED"},
                {"function_id":"fixture.closeOther","status":"REVIEW_UNMATCHED"}])

            self.assertEqual(q("SELECT function_id,status FROM sonar_cancel_audit ORDER BY function_id"),[
                {"function_id":"fixture.cancelCaptured","status":"DEFER_EVIDENCE"},
                {"function_id":"fixture.cancelExplicit","status":"EXPLICIT_CANCEL_EVIDENCE"},
                {"function_id":"fixture.cancelGood","status":"DEFER_EVIDENCE"},
                {"function_id":"fixture.cancelOther","status":"REVIEW_UNMATCHED"}])
            self.assertEqual(q("SELECT function_id FROM sonar_deprecated_interface_data"),[{"function_id":"fixture.deprecated"}])

if __name__=="__main__":
    unittest.main()
