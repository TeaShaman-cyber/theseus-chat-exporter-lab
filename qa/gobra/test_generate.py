import copy
import unittest
from generate import generate,check_certificate

CERT={"function":"fixture.loop","value":"next","bits":64,"lower":0,"upper":10,
      "bases":[{"literal":0}],
      "latches":[{"pre":{"upper":9},"post":None,"cap":10}],
      "target_guard":{"upper":9},"result_lo":1,"result_hi":10}

class GenerateTests(unittest.TestCase):
    def test_exact_obligations(self):
        src,rows=generate([CERT])
        self.assertEqual(len(rows),3)
        self.assertEqual({r["kind"] for r in rows},{"base","latch","target"})
        self.assertIn("requires x <= 9",src)
        self.assertNotIn("assume ",src)
    def test_tampered_certificate(self):
        for key in ("result_hi","upper"):
            c=copy.deepcopy(CERT);c[key]+=1
            with self.assertRaises(ValueError):check_certificate(c)
    def test_empty_is_zero_obligations(self):
        self.assertEqual(generate([])[1],[])
