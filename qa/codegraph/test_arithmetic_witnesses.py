import itertools
import unittest
from arithmetic_witnesses import witnesses, fixed_boundary, evaluate
from generate_boundary_tests import select

class WitnessTests(unittest.TestCase):
    def test_exhaustive_rectangles(self):
        domain=range(-4,4)
        ranges=[(a,b) for a in domain for b in domain if a<=b]
        for op,a,b in itertools.product(('add','sub','mul'),ranges,ranges):
            concrete=[evaluate(op,x,y) for x in range(a[0],a[1]+1) for y in range(b[0],b[1]+1)]
            expected={k for k,p in [('UNDERFLOW',min(concrete)<-4),('OVERFLOW',max(concrete)>3)] if p}
            got=witnesses(op,a,b,3)
            self.assertEqual({w['direction'] for w in got},expected)
            for w in got:
                self.assertTrue(a[0]<=w['lhs']<=a[1] and b[0]<=w['rhs']<=b[1])
                self.assertEqual(w['raw'],evaluate(op,w['lhs'],w['rhs']))
                self.assertEqual(w['wrapped'],(w['raw']+4)%8-4)
    def test_fixed_boundaries(self):
        for op,side,k in itertools.product(('add','sub','mul'),('lhs','rhs'),range(-8,8)):
            actual=fixed_boundary(op,side,k,(-8,7),4)
            safe=[
                x for x in range(-8,8) if -8<=evaluate(op,*( (x,k) if side=='rhs' else (k,x) ))<=7]
            self.assertEqual(actual['safe'],(min(safe),max(safe)) if safe else None)
            for p in actual['adjacent']:
                x,y=p['safe'],p['unsafe']
                self.assertEqual(abs(x-y),1)
                self.assertIn(x,safe)
                self.assertNotIn(y,safe)
                self.assertTrue(-8<=y<=7)
    def test_duration(self):
        r=fixed_boundary('mul','rhs',10**9,(1,2**63-1),64)
        self.assertEqual(r['safe'],(1,9223372036))
        self.assertEqual(r['adjacent'],[{'safe':9223372036,'unsafe':9223372037}])
    def test_negative_constant(self):
        self.assertEqual(fixed_boundary('mul','rhs',-1,(-128,127),8)['safe'],(-127,127))
    def test_no_safe_input(self):
        self.assertIsNone(fixed_boundary('add','rhs',127,(1,127),8)['safe'])

    def test_all_subintervals_boundary_completeness(self):
        domain=range(-4,4)
        for op,side,k,lo,hi in itertools.product(('add','sub','mul'),('lhs','rhs'),domain,domain,domain):
            if lo>hi:continue
            f=lambda x:evaluate(op,x,k) if side=='rhs' else evaluate(op,k,x)
            expected=[x for x in range(lo,hi+1) if -4<=f(x)<=3]
            got=fixed_boundary(op,side,k,(lo,hi),3)
            self.assertEqual(got['safe'],(min(expected),max(expected)) if expected else None)
            pairs={(x,y) for x in expected for y in (x-1,x+1) if lo<=y<=hi and y not in expected}
            self.assertEqual({(p['safe'],p['unsafe']) for p in got['adjacent']},pairs)
    def test_source_binding_refuses_missing_or_ambiguous(self):
        row=dict(function='module/cmd.runAsk',line='284',op='mul',bits='64',fixed_side='rhs',fixed='1000000000',safe='5',unsafe='6')
        self.assertEqual(select([row],'/cmd.runAsk',284,'mul',10**9),row)
        for rows in ([],[row,row],[dict(row,line='285')]):
            with self.assertRaises(ValueError):select(rows,'/cmd.runAsk',284,'mul',10**9)
