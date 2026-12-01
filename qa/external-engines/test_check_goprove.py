import unittest
from check_goprove import accepted

class GateTests(unittest.TestCase):
    def test_source_controls(self):
        self.assertTrue(accepted("source",0," Summary: 0 bugs, 0 warnings.\n"))
        for code, text in [(1," Summary: 1 bugs, 0 warnings."),(0," Summary: 0 bugs, 1 warnings."),
                           (0," Summary: 0 bugs, 0 warnings.\n Summary: 0 bugs, 0 warnings."),
                           (124," Summary: 0 bugs, 0 warnings."),(0,"no report")]:
            self.assertFalse(accepted("source",code,text))
    def test_fixture_controls(self):
        self.assertTrue(accepted("fixture",1," Summary: 2 bugs, 3 warnings."))
        self.assertFalse(accepted("fixture",0," Summary: 0 bugs, 0 warnings."))
        self.assertFalse(accepted("fixture",124," Summary: 2 bugs, 3 warnings."))
