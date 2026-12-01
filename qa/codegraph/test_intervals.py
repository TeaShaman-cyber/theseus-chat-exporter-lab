import unittest
from intervals import machine_range, arithmetic, wrap_hull, analyze_function, restrict

class IntervalTests(unittest.TestCase):
    def test_signed_wrap(self):
        self.assertEqual(wrap_hull(128,128,8),(-128,-128))
        self.assertEqual(wrap_hull(127,128,8),(-128,127))
        self.assertEqual(wrap_hull(-130,-129,8),(126,127))
    def test_arithmetic(self):
        self.assertEqual(arithmetic('add',(1,5),(2,3),8),((3,8),False))
        self.assertEqual(arithmetic('mul',(-3,4),(-2,5),8),((-15,20),False))
        self.assertEqual(arithmetic('mul',(127,127),(2,2),8),((-2,-2),True))
    def test_exhaustive_small_width(self):
        for op,fn in [('add',lambda x,y:x+y),('sub',lambda x,y:x-y),('mul',lambda x,y:x*y)]:
            for a in range(-4,4):
                for b in range(a,4):
                    for c in range(-4,4):
                        for d in range(c,4):
                            (lo,hi),overflow=arithmetic(op,(a,b),(c,d),3)
                            raw=[fn(x,y) for x in range(a,b+1) for y in range(c,d+1)]
                            actual=[(v+4)%8-4 for v in raw]
                            self.assertTrue(lo<=min(actual)<=max(actual)<=hi)
                            self.assertEqual(overflow,any(v < -4 or v > 3 for v in raw))
    def test_guarded_phi(self):
        f={'function':'fixed','blocks':[0,1,2],'cfg':[[0,1],[0,2],[1,2]],
           'nodes':{'p':{'bits':64,'block':-1,'op':'top'},
                    'one':{'bits':64,'block':-1,'op':'const','literal':'1'},
                    'max':{'bits':64,'block':-1,'op':'const','literal':str(2**63-1)},
                    'n':{'bits':64,'block':0,'op':'add','args':['p','one']},
                    'phi':{'bits':64,'block':2,'op':'phi','args':['n','max'],'preds':[0,1]}},
           'guards':[{'block':0,'true':1,'false':2,'value':'n','op':'<=','literal':'0'}],
           'sinks':[{'block':2,'ordinal':1,'line':1,'callee':'io.LimitReader','slot':1,'value':'phi'}]}
        out=analyze_function(f)
        self.assertEqual(out['sinks'][0]['lo'],1)
        self.assertEqual(out['sinks'][0]['hi'],2**63-1)
        self.assertTrue(out['operations'][0]['may_wrap'])
    def test_loop_is_conservative(self):
        f={'function':'loop','blocks':[0,1,2],'cfg':[[0,1],[1,1],[1,2]],
           'nodes':{'x':{'bits':8,'block':-1,'op':'top'}},
           'guards':[{'block':1,'true':1,'false':2,'value':'x','op':'<=','literal':'0'}],
           'sinks':[{'block':2,'ordinal':0,'line':1,'callee':'sink','slot':0,'value':'x'}]}
        self.assertEqual(analyze_function(f)['sinks'][0]['lo'],-128)

    def test_guard_and_conversion_boundaries(self):
        self.assertEqual(restrict((-128,127),'<=',0,False),(1,127))
        self.assertIsNone(restrict((1,10),'<=',0,True))
        self.assertEqual(wrap_hull(255,255,8),(-1,-1))
