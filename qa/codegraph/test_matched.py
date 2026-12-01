import unittest
from matched import Graph, summarize, explicit_returns

class MatchedTests(unittest.TestCase):
    def test_separate_sites_and_slots(self):
        nodes={x:x.split('|')[0] for x in ('f|p:0','f|p:1','f|r:0','f|r:1','g|p:0','g|p:1','g|i:0:1:s:0','g|i:0:1:s:1','g|i:0:2:s:0','g|i:0:2:s:1','g|r:0')}
        edges=[
            ('f|p:0','f|r:0','return',''),('f|p:1','f|r:1','return',''),
            ('g|p:0','f|p:0','call_argument','site1'),('g|p:1','f|p:1','call_argument','site1'),
            ('g|p:1','f|p:0','call_argument','site2'),
            ('f|r:0','g|i:0:1:s:0','call_return','site1'),
            ('f|r:1','g|i:0:1:s:1','call_return','site1'),
            ('f|r:0','g|i:0:2:s:0','call_return','site2'),
            ('f|r:1','g|i:0:2:s:1','call_return','site2'),
            ('g|i:0:1:s:0','g|r:0','return','')]
        graph=Graph(nodes,edges)
        pairs,shortcuts,local=summarize(graph)
        self.assertIn(('g|p:0','g|r:0'),pairs)
        self.assertNotIn(('g|p:1','g|r:0'),pairs)
        self.assertNotIn(('g|p:1','g|i:0:1:s:0','site1'),shortcuts)
        self.assertEqual(explicit_returns(graph),pairs)

    def test_recursive_summary_least_fixed_point(self):
        nodes={x:'f' for x in ('f|p:0','f|p:1','f|r:0','f|i:0:0')}
        graph=Graph(nodes,[('f|p:0','f|r:0','return',''),('f|p:1','f|p:0','call_argument','rec'),
              ('f|r:0','f|i:0:0','call_return','rec'),('f|i:0:0','f|r:0','return','')])
        self.assertEqual(summarize(graph)[0],{('f|p:0','f|r:0'),('f|p:1','f|r:0')})

    def test_no_invented_opaque_transfer(self):
        graph=Graph({'f|p:0':'f','f|r:0':'f'},[])
        self.assertEqual(summarize(graph)[0],set())

    def test_real_go_nested_calls(self):
        import csv
        import pathlib
        import subprocess
        import tempfile
        here=pathlib.Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/"go.mod").write_text("module matchedfixture\n\ngo 1.27.3\n")
            (root/"fixture.go").write_text("""package fixture
func pair(a,b string)(string,string){return a,b}
func relay(a,b string)string{x,_:=pair(a,b);return x}
func caller(a,b string)string{x:=relay(a,b);_ = relay(b,a);return x}
""")
            out=root/"out"
            subprocess.run(["go","run","-mod=readonly",".",str(root),str(out)],cwd=here,check=True)
            with (out/"provenance_nodes.csv").open() as f:
                nodes={r["id"]:r["function_id"] for r in csv.DictReader(f)}
            with (out/"provenance_edges.csv").open() as f:
                edges=[(r["src"],r["dst"],r["kind"],r["callsite"]) for r in csv.DictReader(f)]
            g=Graph(nodes,edges)
            pairs,_,_=summarize(g)
            self.assertEqual(pairs,explicit_returns(g))
            self.assertIn(("matchedfixture.caller|p:0","matchedfixture.caller|r:0"),pairs)
            self.assertNotIn(("matchedfixture.caller|p:1","matchedfixture.caller|r:0"),pairs)
