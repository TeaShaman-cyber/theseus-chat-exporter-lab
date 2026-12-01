import json
import pathlib
import subprocess
import tempfile
import unittest
from symbolic_paths import classify, extrema, relation, constrain, bounds, trunc_div

class SymbolicPathsTests(unittest.TestCase):
    def test_real_ssa(self):
        here=pathlib.Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/'go.mod').write_text('module pathfixture\n\ngo 1.27.3\n')
            (root/'f.go').write_text('''package pathfixture
func cancel(x int64) int64 { return x-x }
func linked(x int64) int64 { if x<0 || x>100 {return 0};y:=x+1;return y-x }
func unsafe(x int64) int64 { if x<0 {return 0};return x+1 }
func bounded(x int64) int64 {d:=int64(1000000000);for i:=int64(0);i<x&&i<3;i++{d*=2};return d}
func scaled(x int64) int64 {if x<1024{return 0};d:=int64(1024);for m:=x/1024;m>=1024;m/=1024{d*=1024};return d}
func correlated(x int64) int64 { if x<0 || x>100 {return 0}; y:=x+1; if y<=x {return x+x};return y-x }
func unbounded(x int64) int64 { d:=int64(1);for i:=int64(0);i<x;i++{d*=2};return d }
''')
            out=root/'out'
            subprocess.run(['go','run','-mod=readonly','.',str(root),str(out)],cwd=here,check=True)
            fs={f['function']:f for f in map(json.loads,(out/'numeric_projection.jsonl').read_text().splitlines())}
            def check(fn,op):
                f=fs['pathfixture.'+fn]
                targets=[v for v,n in f['nodes'].items() if n['op']==op]
                self.assertEqual(len(targets),1)
                return classify(f,targets[0])
            self.assertEqual(check('cancel','sub')['status'],'SAFE_IN_COMPLETE_MODEL')
            self.assertEqual(check('linked','sub')['status'],'SAFE_IN_COMPLETE_MODEL')
            self.assertEqual(check('unsafe','add')['status'],'ABSTRACT_WITNESS')
            self.assertEqual(check('bounded','mul')['status'],'SAFE_IN_COMPLETE_MODEL')
            self.assertEqual(check('unbounded','mul')['status'],'UNKNOWN_BUDGET')
            self.assertEqual(check('scaled','mul')['status'],'SAFE_IN_COMPLETE_MODEL')
            f=fs['pathfixture.correlated']
            target=next(v for v,n in f['nodes'].items() if n['op']=='add' and n.get('args',[None,None])[0]==n.get('args',[None,None])[1])
            self.assertEqual(classify(f,target)['status'],'UNREACHED_IN_MODEL')
    def test_budget_not_safe(self):
        f={'function':'loop','blocks':[0,1],'cfg':[[0,1],[1,1]],'guards':[],
           'nodes':{'x':{'op':'const','literal':'1','bits':64,'block':-1,'ordinal':-1},
                    'y':{'op':'add','args':['x','x'],'bits':64,'block':1,'ordinal':0}}}
        self.assertEqual(classify(f,'y',visit_limit=2)['status'],'UNKNOWN_BUDGET')

    def test_affine_extrema_and_guards_exhaustive(self):
        import itertools, operator
        for a,b,c,d in itertools.product(range(-2,3),repeat=4):
            x=('x',a,b);y=('x',c,d);ds={'x':(-4,3)}
            vals=[(a*k+b,c*k+d) for k in range(-4,4)]
            for op,fn in [('add',operator.add),('sub',operator.sub),('mul',operator.mul)]:
                lo,hi=extrema(op,x,y,ds)
                self.assertEqual((lo[0],hi[0]),(min(fn(u,v) for u,v in vals),max(fn(u,v) for u,v in vals)))
            for op,fn in [('<',operator.lt),('<=',operator.le),('>',operator.gt),('>=',operator.ge),('==',operator.eq),('!=',operator.ne)]:
                for truth in (False,True):
                    expected=[k for k in range(-4,4) if fn(a*k+b,c*k+d)==truth]
                    nd=dict(ds);ok=relation(x,y,nd,op,truth)
                    if expected:
                        self.assertTrue(ok)
                        self.assertTrue(nd['x'][0]<=min(expected)<=max(expected)<=nd['x'][1])
    def test_independent_relation_overapproximation(self):
        import itertools,operator
        for op,fn in [('<',operator.lt),('<=',operator.le),('>',operator.gt),('>=',operator.ge),('==',operator.eq),('!=',operator.ne)]:
            for a,b,c,d in itertools.product(range(-2,3),repeat=4):
                if a>b or c>d:continue
                for truth in (False,True):
                    ds={'x':(a,b),'y':(c,d)}
                    pairs=[(u,v) for u in range(a,b+1) for v in range(c,d+1) if fn(u,v)==truth]
                    ok=relation(('x',1,0),('y',1,0),ds,op,truth)
                    if pairs:
                        self.assertTrue(ok)
                        self.assertTrue(all(ds['x'][0]<=u<=ds['x'][1] and ds['y'][0]<=v<=ds['y'][1] for u,v in pairs))
    def test_signed_division(self):
        self.assertEqual(trunc_div(-7,3),-2)
        self.assertEqual(trunc_div(7,-3),-2)
        self.assertEqual(trunc_div(-7,-3),2)
