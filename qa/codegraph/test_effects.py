import unittest
from effects import propagate

class EffectsTests(unittest.TestCase):
    def test_cycle_and_isolate(self):
        actual, _ = propagate(4, [(1,2),(2,1),(2,3)], [(3,0),(2,1)])
        self.assertEqual(actual, [3,3,1,0])

    def test_direction_and_distinct_seeds(self):
        actual, _ = propagate(3, [(1,2),(1,3)], [(1,0),(2,1),(3,2)])
        self.assertEqual(actual, [7,2,4])

    def test_empty_seed(self):
        self.assertEqual(propagate(2, [(1,2),(2,1)], [])[0], [0,0])

    def test_invalid_edge(self):
        with self.assertRaises(ValueError):
            propagate(2, [(1,3)], [])

if __name__ == "__main__":
    unittest.main()
