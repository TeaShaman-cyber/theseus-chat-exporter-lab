import csv
import json
import pathlib
import subprocess
import tempfile
import unittest
from interval_flow import Analyzer, load_projection
from reaching import run as reaching_run

class FlowTests(unittest.TestCase):
    def test_actual_go_projection(self):
        here=pathlib.Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            (root/'go.mod').write_text('module flowfixture\n\ngo 1.27.3\n')
            (root/'f.go').write_text('''package flowfixture
import ("io";"context";"time")
func inc(x int64) int64 { return x+1 }
func pair(x int64)(int64,int64){return x+1,x+2}
func calls(r io.Reader) { io.LimitReader(r,inc(4)); io.LimitReader(r,inc(9)); a,b:=pair(20);io.LimitReader(r,a);io.LimitReader(r,b) }
func loop(c context.Context) { for i:=int64(0);i<3;i++ {context.WithTimeout(c,time.Duration(i+1)*time.Second)} }
func memory(x int64) (n int64) { defer func(){}(); if x>0 {n=7}else{n=9}; return }
func local(r io.Reader,x int64)(n int64){defer func(){}();if x>0 {n=7}else{n=9};io.LimitReader(r,n);n=11;io.LimitReader(r,n);return}
func unsafe(r io.Reader,x int64){io.LimitReader(r,x+1)}
func recur(x int64)int64{if x==0{return 0};return recur(x-1)}
func recursive(r io.Reader,x int64){io.LimitReader(r,recur(x))}
''')
            out=root/'out'
            subprocess.run(['go','run','-mod=readonly','.',str(root),str(out)],cwd=here,check=True)
            reaching_run(out,out/'reaching')
            a=Analyzer(load_projection(out))
            rows=a.run()
            def sinks(name):
                return [(r['lo'],r['hi']) for r in rows['sinks'] if r['function']=='flowfixture.'+name]
            self.assertEqual(sinks('calls'),[(5,5),(10,10),(21,21),(22,22)])
            self.assertEqual(sinks('loop'),[(1000000000,3000000000)])
            self.assertEqual(sinks('local'),[(7,9),(11,11)])
            self.assertEqual(sinks('unsafe'),[(-(1<<63),(1<<63)-1)])
            self.assertEqual(sinks('recursive'),[(-(1<<63),(1<<63)-1)])
            self.assertTrue(any(r['may_wrap'] for r in rows['operations'] if r['function']=='flowfixture.unsafe'))
            self.assertTrue(all(not r['may_wrap'] for r in rows['operations'] if r['function']=='flowfixture.loop'))
            self.assertTrue(rows['loads'])
            # Remove independent RD facts: a tracked load may no longer be narrowed.
            fs=load_projection(out)
            for f in fs.values():f['rd']={}
            rows=Analyzer(fs).run()
            self.assertTrue(any(r['function']=='flowfixture.local' and r['lo']==-(1<<63) for r in rows['sinks']))
