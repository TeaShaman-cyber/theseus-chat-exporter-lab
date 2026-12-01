import unittest
from numeric_report import classify_sites

class NumericReportTests(unittest.TestCase):
    def test_empty_is_not_proof(self):
        report = classify_sites([], [])
        self.assertEqual(report["sites"], [])
        self.assertEqual(report["status"], "NO_APPLICABLE_OPERATIONS")

    def test_abstract_wrap_is_not_a_confirmed_defect(self):
        f = {"function":"f","blocks":[0],"cfg":[],"guards":[],"sinks":[],
             "nodes":{"x":{"op":"top","bits":8,"block":-1},
                      "one":{"op":"const","literal":"1","bits":8,"block":-1},
                      "sum":{"op":"add","bits":8,"block":0,"ordinal":0,"args":["x","one"]}}}
        report = classify_sites([f],[{"function":"f","value":"sum","may_wrap":True}])
        self.assertEqual(report["sites"][0]["status"],"ABSTRACT_WITNESS")
        self.assertEqual(report["status"],"REVIEW_REQUIRED")
