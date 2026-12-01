import json
import pathlib
import subprocess
import tempfile
import unittest
from loop_invariants import certify
from verify_loop_invariants import verify

class LoopInvariantTests(unittest.TestCase):
    def test_real_ssa(self):
        here=pathlib.Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/'go.mod').write_text('module loopfixture\n\ngo 1.27.3\n')
            (root/'f.go').write_text('''package loopfixture
func ranged(a []int) int { for i := range a { if a[i] == 0 { return i } }; return -1 }
func counted(n int64) int64 { i:=int64(0);for i<n{i++};return i }
func fixed() int64 {i:=int64(0);for i<1000{i++};return i}
func unsafe(n int64) int64 { i:=int64(0);for i<=n{i++};return i }
func unknown(start,n int64) int64 { i:=start;for i<=n{i++};return i }
func wrong(n int64) int64 { i:=int64(0);for i<n{i+=2};return i }
func two(a []int) int {for i:=range a {if a[i]==0 {continue};if a[i]==1 {continue};return i};return -1}
''')
            out=root/'out'
            subprocess.run(['go','run','-mod=readonly','.',str(root),str(out)],cwd=here,check=True)
            fs={f['function']:f for f in map(json.loads,(out/'numeric_projection.jsonl').read_text().splitlines())}
            for name in ('ranged','counted','fixed','two'):
                f=fs['loopfixture.'+name]
                cs=certify(f)
                self.assertTrue(cs,name)
                for c in cs:verify(f,c)
            for name in ('unsafe','unknown','wrong'):
                self.assertFalse(certify(fs['loopfixture.'+name]),name)
    def test_bypass_and_bad_entry(self):
        f={'function':'test','blocks':[0,1,2,3,4],'cfg':[[0,1],[1,2],[1,3],[2,4],[3,4],[4,1]],'guards':[],
           'relations':[{'block':1,'true':2,'false':3,'left':'next','right':'bound','op':'<'}],
           'nodes':{'base':{'op':'const','literal':'-1','bits':8,'block':-1},
                    'one':{'op':'const','literal':'1','bits':8,'block':-1},
                    'bound':{'op':'top','bits':8,'block':-1},
                    'phi':{'op':'phi','args':['base','next'],'preds':[0,4],'bits':8,'block':1,'ordinal':0},
                    'next':{'op':'add','args':['phi','one'],'bits':8,'block':1,'ordinal':1}}}
        self.assertFalse(certify(f))
        f['cfg'].remove([3,4])
        c=certify(f)[0]
        verify(f,c)
        bad=dict(c,upper=127)
        with self.assertRaises((AssertionError,ValueError)):verify(f,bad)
        f['nodes']['base']['literal']='127'
        self.assertFalse(certify(f))
    def test_guard_after_increment_not_enough_at_max(self):
        f={'function':'test','blocks':[0,1,2,3],'cfg':[[0,1],[1,2],[1,3],[2,1]],'guards':[],
           'relations':[{'block':1,'true':2,'false':3,'left':'next','right':'bound','op':'<='}],
           'nodes':{'base':{'op':'const','literal':'0','bits':8,'block':-1},
                    'one':{'op':'const','literal':'1','bits':8,'block':-1},
                    'bound':{'op':'top','bits':8,'block':-1},
                    'phi':{'op':'phi','args':['base','next'],'preds':[0,2],'bits':8,'block':1,'ordinal':0},
                    'next':{'op':'add','args':['phi','one'],'bits':8,'block':1,'ordinal':1}}}
        self.assertFalse(certify(f))

    def test_exhaustive_small_induction(self):
        # Independent concrete machine execution on all 4-bit entries and
        # bounds, for pre-test and post-increment guards, with cycle cutoff
        # only when the exact machine state repeats.
        import operator
        for pre in (False,True):
            for op,cmp in (('<',operator.lt),('<=',operator.le)):
                for base in range(-8,8):
                    for limit in range(-8,8):
                        ns={'base':{'op':'const','literal':str(base),'bits':4,'block':-1},
                            'one':{'op':'const','literal':'1','bits':4,'block':-1},
                            'phi':{'op':'phi','args':['base','next'],'preds':[0,2],'bits':4,'block':1,'ordinal':0},
                            'next':{'op':'add','args':['phi','one'],'bits':4,'block':2 if pre else 1,'ordinal':1}}
                        f={'function':'tiny','blocks':[0,1,2,3],'cfg':[[0,1],[1,2],[1,3],[2,1]],'guards':[
                            {'block':1,'true':2,'false':3,'value':'phi' if pre else 'next','op':op,'literal':str(limit)}],
                            'nodes':ns}
                        cs=certify(f)
                        for c in cs:verify(f,c)
                        x=base;seen=set();raws=[]
                        while x not in seen:
                            seen.add(x)
                            if pre and not cmp(x,limit):break
                            raw=x+1;raws.append(raw)
                            y=(raw+8)%16-8
                            if not pre and not cmp(y,limit):break
                            x=y
                        if cs:
                            self.assertTrue(all(-8<=r<=7 for r in raws))
                            for c in cs:
                                self.assertTrue(all(c['result_lo']<=r<=c['result_hi'] for r in raws))
        # A guard in a successor block must be valid even when the update
        # is at the iteration entry (header dominates all local blocks).
        f={'function':'later','blocks':[0,1,2,3,4],'cfg':[[0,1],[1,2],[2,3],[2,4],[3,1]],
           'guards':[{'block':2,'true':3,'false':4,'value':'next','op':'<','literal':'7'}],
           'nodes':{'base':{'op':'const','literal':'0','bits':4,'block':-1},
                    'one':{'op':'const','literal':'1','bits':4,'block':-1},
                    'phi':{'op':'phi','args':['base','next'],'preds':[0,3],'bits':4,'block':1,'ordinal':0},
                    'next':{'op':'add','args':['phi','one'],'bits':4,'block':1,'ordinal':1}}}
        c=certify(f)[0];verify(f,c)
        self.assertEqual(c['result_hi'],7)
