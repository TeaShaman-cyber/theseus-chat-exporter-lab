import unittest

from whole_verify import closure, components, digest


class GraphTest(unittest.TestCase):
    def test_isolated_vertex_and_cycle(self):
        rows, witnesses = closure(4, [(1, 2), (2, 1), (2, 3)])
        self.assertEqual(rows, [[1,2,3], [1,2,3], [3], [4]])
        self.assertEqual(components(rows), [[1,2], [3], [4]])
        self.assertEqual(witnesses[0], [(1,2),(2,3)])

    def test_invalid_endpoint(self):
        with self.assertRaises(AssertionError):
            closure(2, [(1,3)])

    def test_digest_changes_for_different_reachability(self):
        self.assertNotEqual(digest([[1,2],[2]]), digest([[1],[2]]))


if __name__ == "__main__":
    unittest.main()
