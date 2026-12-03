import unittest
from python_crap import function_rows


class PythonCrapTests(unittest.TestCase):
    SOURCE = 'def f(x):\n    if x:\n        return 1\n    return 0\n'

    def test_formula_and_zero(self):
        for covered, expected in [(0, 6), (2, 2.5), (4, 2)]:
            with self.subTest(covered=covered):
                row, = function_rows('example.py', self.SOURCE, {'f': {'start_line': 1, 'summary': {'covered_lines': covered, 'num_statements': 4}}})
                self.assertEqual(row['crap'], expected)
                self.assertEqual(row['status'], 'MEASURED')

    def test_missing_and_ambiguous_evidence(self):
        for regions in ({}, {'f': {'start_line': 2}}, {'f': {'start_line': 1}, 'g': {'start_line': 1}}, {'g': {'start_line': 1, 'summary': {'covered_lines': 4, 'num_statements': 4}}}, {'f': {'start_line': 1, 'summary': {'covered_lines': 0, 'num_statements': 0}}}):
            with self.subTest(regions=regions):
                row, = function_rows('example.py', self.SOURCE, regions)
                self.assertIsNone(row['crap'])
                self.assertEqual(row['status'], 'UNKNOWN')

    def test_method_and_closure_count(self):
        source = 'class C:\n    def m(self):\n        def inner():\n            return 1\n        return inner()\n'
        rows = function_rows('example.py', source, {})
        self.assertEqual(sorted(row['line'] for row in rows), [2, 3])


if __name__ == '__main__':
    unittest.main()
