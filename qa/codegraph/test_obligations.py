"""Integration controls for graph-derived resource and result obligations."""
import json
import pathlib
import subprocess
import tempfile
import unittest

HERE=pathlib.Path(__file__).resolve().parent

class ObligationsTest(unittest.TestCase):
    def test_graph_obligations(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/"go.mod").write_text("module fixture\n\ngo 1.27.3\n")
            (root/"fixture.go").write_text((HERE/"fixtures/sonar_graph.go.txt").read_text())
            out=root/"out"
            subprocess.run(["go","run","-mod=readonly",".",str(root),str(out)],cwd=HERE,check=True)
            db=out/"fixture.duckdb"
            sql="\n".join(f"CREATE TABLE {name} AS SELECT * FROM read_csv_auto('{out/name}.csv',header=true);" for name in ("calls","defuse","instructions","cfg","functions"))
            sql += "\nCREATE VIEW static_reach AS SELECT id root,id node FROM functions; CREATE VIEW global_risk AS SELECT *,0.0 crap FROM functions;\n"
            subprocess.run(["duckdb","-bail",str(db)],input=sql+(HERE/"sonar_rules.sql").read_text()+(HERE/"obligations.sql").read_text(),text=True,check=True,stdout=subprocess.DEVNULL)
            def q(s):
                return json.loads(subprocess.check_output(["duckdb","-readonly","-json",str(db),"-c",s],text=True))
            self.assertEqual(q("SELECT function_id,status FROM http_close_obligations ORDER BY function_id"),[
                {"function_id":"fixture.closeConditional","status":"REVIEW_BYPASS"},
                {"function_id":"fixture.closeGood","status":"NO_BYPASS_IN_CFG"},
                {"function_id":"fixture.closeMissing","status":"REVIEW_BYPASS"},
                {"function_id":"fixture.closeOther","status":"REVIEW_BYPASS"}])
            self.assertEqual(q("SELECT function_id FROM unused_read_error"),[{"function_id":"fixture.readIgnored"}])

if __name__=="__main__":
    unittest.main()
