import unittest
from reaching import Event, solve

class ReachingTests(unittest.TestCase):
    def test_merge_and_overwrite(self):
        events=[Event(0,0,'alloc',''),Event(0,1,'store','initial'),
                Event(1,0,'store','left'),Event(2,0,'store','right'),
                Event(3,0,'load','join'),Event(3,1,'store','new'),Event(3,2,'load','after')]
        got=solve({0,1,2,3},[(0,1),(0,2),(1,3),(2,3)],events)
        self.assertEqual({(a.value,b.value) for a,b in got},{('left','join'),('right','join'),('new','after')})

    def test_loop_and_zero_initialization(self):
        events=[Event(0,0,'alloc',''),Event(1,0,'load','read'),Event(1,1,'store','next')]
        got=solve({0,1,2},[(0,1),(1,1),(1,2)],events)
        self.assertEqual({(a.kind,a.value,b.value) for a,b in got},{('alloc','','read'),('store','next','read')})

    def test_reallocation_kills_and_unreachable(self):
        events=[Event(0,0,'alloc',''),Event(1,0,'load','read'),Event(1,1,'store','next'),Event(2,0,'store','dead')]
        got=solve({0,1,2},[(0,1),(1,0),(2,1)],events)
        self.assertEqual({(a.kind,a.value,b.value) for a,b in got},{('alloc','','read')})

    def test_read_before_rewrite(self):
        events=[Event(0,0,'alloc',''),Event(0,1,'store','a'),Event(0,2,'load','read'),Event(0,3,'store','b')]
        self.assertEqual({(a.value,b.value) for a,b in solve({0},[],events)},{('a','read')})

    def test_invalid_coordinate(self):
        with self.assertRaises(ValueError):
            solve({0},[],[Event(1,0,'store','a')])

    def test_real_ssa_memory_scope(self):
        import csv
        import pathlib
        import subprocess
        import tempfile
        here=pathlib.Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/"go.mod").write_text("module memoryfixture\n\ngo 1.27.3\n")
            (root/"fixture.go").write_text("""package fixture
func local(a string) string { defer func(){}(); return a }
func escaped(a string) *string { return &a }
""")
            out=root/"out"
            subprocess.run(["go","run","-mod=readonly",".",str(root),str(out)],cwd=here,check=True)
            with (out/"memory_events.csv").open() as f:
                rows=list(csv.DictReader(f))
            self.assertTrue(any(r["function_id"]=="memoryfixture.local" and r["kind"]=="store" for r in rows))
            self.assertFalse(any(r["function_id"]=="memoryfixture.escaped" for r in rows))
            from reaching import run
            run(out,out/"reaching")
            with (out/"reaching"/"edges.csv").open() as f:
                edges=list(csv.DictReader(f))
            self.assertTrue(any(r["src"]=="memoryfixture.local|p:0" for r in edges))
