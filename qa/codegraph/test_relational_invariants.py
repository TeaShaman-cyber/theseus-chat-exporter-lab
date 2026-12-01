import copy,json,subprocess,tempfile,unittest
from pathlib import Path
from loop_invariants import certify as unit
from relational_invariants import infer,verify

class RelationalTests(unittest.TestCase):
    def test_real_ssa(self):
        here=Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'go.mod').write_text('module relationfixture\n\ngo 1.27.3\n')
            (root/'f.go').write_text('''package relationfixture
func count(a []bool) int { n:=0;for _,v:=range a {if v {n++}};return n }
func twice(a []bool) int { n:=0;for _,v:=range a {if v {n+=2}};return n }
func bad(a []bool) int { n:=1;for _,v:=range a {if v {n++}};return n }
''')
            out=root/'out'
            subprocess.run(['go','run','-mod=readonly','.',str(root),str(out)],cwd=here,check=True)
            fs={f['function']:f for f in map(json.loads,(out/'numeric_projection.jsonl').read_text().splitlines())}
            f=fs['relationfixture.count'];cs=infer(f,unit(f))
            self.assertTrue(cs)
            for c in cs:verify(f,c,unit(f))
            bad=copy.deepcopy(cs[0]);bad['offset']+=1
            with self.assertRaises((AssertionError,ValueError)):verify(f,bad,unit(f))
            for name in ('twice','bad'):
                f=fs['relationfixture.'+name]
                self.assertFalse(infer(f,unit(f)),name)
