import unittest
from algorithms import analyze, bfs, floyd_warshall, kosaraju


class AlgorithmTests(unittest.TestCase):
    def test_shortest_witness_not_longer_detour(self):
        edges = [(1,2),(2,3),(1,3),(3,4)]
        distance, parent = bfs(5, edges, 1)
        self.assertEqual(distance, [0,1,1,2,-1])
        self.assertEqual(parent[3], 1)
        self.assertEqual(floyd_warshall(5, edges)[0], distance)

    def test_scc_condensation_and_isolate(self):
        edges = [(1,2),(2,1),(2,3),(3,4),(4,3)]
        self.assertEqual(kosaraju(5, edges), [[1,2],[3,4],[5]])
        r = analyze(5,edges)
        self.assertEqual(r["components"], [[1,2],[3,4],[5]])
        self.assertEqual(r["condensation_edges"], [[1,2]])
        self.assertEqual(sorted(r["topological_order"]), [1,2,3])
        self.assertLess(r["topological_order"].index(1),r["topological_order"].index(2))

    def test_invalid_endpoint(self):
        with self.assertRaises(ValueError):
            analyze(2, [(1,3)])

if __name__ == "__main__":
    unittest.main()
