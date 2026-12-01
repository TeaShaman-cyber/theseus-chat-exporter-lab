import json
import pathlib
import subprocess
import tempfile
import unittest
from field_contracts import analyze

class FieldContractsTests(unittest.TestCase):
    def test_real_ssa_contracts(self):
        here=pathlib.Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/'go.mod').write_text('module fieldfixture\n\ngo 1.27.3\n')
            (root/'f.go').write_text('''package fieldfixture
import ("fmt";"io")
type C struct { N int64; R int64 }
type Options struct { N int64 }
func load(n int64, fail bool)(C,error){c:=C{N:n,R:n};if fail{return c,fmt.Errorf("failed")};if c.N<=0 {c.N=3};if c.R<0 {c.R=0};return c,nil}
func good(r io.Reader,o *Options,n int64){c,e:=load(n,false);if e!=nil{return};if o.N>0 {c.N=o.N};io.LimitReader(r,c.N);io.LimitReader(r,c.R)}
func bad(r io.Reader,n int64){c,_:=load(n,true);io.LimitReader(r,c.N)}
func overwrite(r io.Reader,n int64){c,e:=load(n,false);if e!=nil{return};c.N=-1;io.LimitReader(r,c.N)}
func mutate(c *C){c.N=-7}
func escaped(r io.Reader,n int64){c,e:=load(n,false);if e!=nil{return};mutate(&c);io.LimitReader(r,c.N)}
func captured(r io.Reader,n int64){c,e:=load(n,false);if e!=nil{return};f:=func(){fmt.Println(c.R)};f();io.LimitReader(r,c.N)}
func capturedWrite(r io.Reader,n int64){c,e:=load(n,false);if e!=nil{return};f:=func(){c.N=-1};f();io.LimitReader(r,c.N)}
func loadTwo(n int64)(C,error,error){c:=C{N:n,R:n};if n<0{return c,nil,fmt.Errorf("failed")};if c.N<=0{c.N=3};return c,nil,nil}
func wrongSlot(r io.Reader,n int64){c,e,_:=loadTwo(n);if e!=nil{return};io.LimitReader(r,c.N)}
func correctSlot(r io.Reader,n int64){c,_,e:=loadTwo(n);if e!=nil{return};io.LimitReader(r,c.N)}
func unrelated(r io.Reader,o *Options,n int64){c,e:=load(n,false);if e!=nil{return};if o.N>0 {c.N=n};io.LimitReader(r,c.N)}
''')
            out=root/'out'
            subprocess.run(['go','run','-mod=readonly','.',str(root),str(out)],cwd=here,check=True)
            data=analyze(out)
            contracts={(r['function'],r['field']):(r['lo'],r['hi']) for r in data['contracts']}
            self.assertEqual(contracts['fieldfixture.load','N'],(1,2**63-1))
            self.assertEqual(contracts['fieldfixture.load','R'],(0,2**63-1))
            def loads(name):
                return [(r['lo'],r['hi']) for r in data['loads'] if r['function']=='fieldfixture.'+name and r['status']=='NARROW']
            self.assertIn((1,2**63-1),loads('good'))
            self.assertIn((0,2**63-1),loads('good'))
            self.assertEqual(loads('bad'),[])
            self.assertIn((-1,-1),loads('overwrite'))
            self.assertEqual(loads('escaped'),[])
            self.assertEqual(loads('unrelated'),[])
            self.assertIn((1,2**63-1),loads('captured'))
            self.assertEqual(loads('capturedWrite'),[])
            self.assertEqual(loads('wrongSlot'),[])
            self.assertIn((1,2**63-1),loads('correctSlot'))
            from collections import defaultdict
            from interval_flow import Analyzer,load_projection
            from reaching import run as reaching_run
            seeds=defaultdict(dict)
            for x in data['loads']:
                if x['status']=='NARROW':seeds[x['function']][x['value']]=[x['lo'],x['hi']]
            reaching_run(out,out/'reaching')
            result=Analyzer(load_projection(out,seeds)).run()
            def sinks(name):
                return [(r['lo'],r['hi']) for r in result['sinks'] if r['function']=='fieldfixture.'+name]
            self.assertEqual(sinks('good'),[(1,2**63-1),(0,2**63-1)])
            self.assertEqual(sinks('overwrite'),[(-1,-1)])
            self.assertEqual(sinks('wrongSlot'),[(-(1<<63),2**63-1)])
