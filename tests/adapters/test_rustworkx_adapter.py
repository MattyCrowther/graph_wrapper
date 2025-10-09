import unittest
from typing import Any, Mapping
import sys
import os

sys.path.insert(0,os.path.join("..",".."))

from interfaces.rustworkx_adapter import RXAdapter

class TestRXAdapter(unittest.TestCase):

    def setUp(self):
        self.a = RXAdapter(directed=False)

    # ---------------- construction / inspection ----------------

    def test_add_nodes_and_counts(self):
        self.a.add_nodes(["a", "b", "a"])
        self.assertEqual(self.a.number_of_nodes(), 2)
        self.assertEqual(set(self.a.nodes()), {"a", "b"})

    def test_add_edges_and_edges_iter(self):
        self.a.add_edges([("a", "b"), ("b", "c"), ("c", "d", {"w": 2})])
        es = list(self.a.edges())
        self.assertEqual(self.a.number_of_edges(), 3)
        self.assertTrue(all(len(e) == 3 for e in es))

    # ---------------- queries ----------------

    def test_neighbors_and_has_edge(self):
        self.a.add_edges([("a", "b"), ("b", "c")])
        self.assertEqual(set(self.a.neighbors("a")), {"b"})
        self.assertTrue(self.a.has_edge("a", "b"))
        self.assertFalse(self.a.has_edge("a", "c"))

    def test_degree_and_directed_flag(self):
        und = RXAdapter(directed=False)
        und.add_edges([("u", "v"), ("u", "w")])
        self.assertFalse(und.is_directed())
        self.assertEqual(und.degree("u"), 2)

        direc = RXAdapter(directed=True)
        direc.add_edges([("x", "y"), ("z", "x")])  # deg(x) = out(1)+in(1)=2
        self.assertTrue(direc.is_directed())
        self.assertEqual(direc.degree("x"), 2)

    # ---------------- attributes ----------------

    def test_node_attr_merge_and_replace(self):
        self.a.add_nodes(["n"])
        self.a.set_node_data("n", {"color": "red"})
        self.a.set_node_data("n", {"size": 3})
        nd: Mapping[str, Any] = self.a.get_node_data("n")
        self.assertEqual(dict(nd), {"color": "red", "size": 3})

        self.a.set_node_data("n", {"only": True}, merge=False)
        nd2: Mapping[str, Any] = self.a.get_node_data("n")
        self.assertEqual(dict(nd2), {"only": True})

    def test_edge_attr_merge_and_replace(self):
        self.a.add_edges([("a", "b")])
        self.a.set_edge_data("a", "b", {"w": 1})
        self.a.set_edge_data("a", "b", {"cap": 5})
        ed = self.a.get_edge_data("a", "b")
        self.assertEqual(dict(ed), {"w": 1, "cap": 5})

        self.a.set_edge_data("a", "b", {"x": 7}, merge=False)
        ed2 = self.a.get_edge_data("a", "b")
        self.assertEqual(dict(ed2), {"x": 7})

    # ---------------- mutation ----------------

    def test_remove_edge_node_clear(self):
        self.a.add_edges([("a", "b"), ("b", "c")])
        self.a.remove_edge("a", "b")
        self.assertFalse(self.a.has_edge("a", "b"))

        self.a.remove_node("b")
        self.assertNotIn("b", set(self.a.nodes()))
        self.assertFalse(self.a.has_edge("b", "c"))

        self.a.clear()
        self.assertEqual(self.a.number_of_nodes(), 0)
        self.assertEqual(self.a.number_of_edges(), 0)

    # ---------------- algorithms ----------------

    def test_bfs_shortest_path_unweighted(self):
        self.a.add_edges([("s", "a"), ("a", "t"), ("s", "t")])
        path = self.a.bfs_shortest_path("s", "t")
        self.assertEqual(path, ["s", "t"])

    def test_dijkstra_weighted(self):
        self.a.add_edges([
            ("s", "a", {"w": 10}),
            ("s", "t", {"w": 2}),
            ("t", "a", {"w": 1}),
        ])
        path = self.a.dijkstra("s", "a", weight="w")
        self.assertEqual(path, ["s", "t", "a"])

    def test_astar_euclidean_heuristic(self):
        # coordinates for admissible Euclidean heuristic
        pos = {"A": (0.0, 0.0), "B": (1.0, 0.0), "C": (2.0, 0.0), "D": (1.0, 1.0)}

        def dist(p, q):
            import math
            x1, y1 = pos[p]; x2, y2 = pos[q]
            return math.hypot(x2 - x1, y2 - y1)

        # edges weighted by true Euclidean distance
        self.a.add_edges([
            ("A", "B", {"w": dist("A", "B")}),
            ("B", "C", {"w": dist("B", "C")}),
            ("A", "D", {"w": dist("A", "D")}),
            ("D", "C", {"w": dist("D", "C")}),
        ])

        # admissible heuristic = straight-line distance to goal
        def h(u, v):
            return dist(u, v)

        path = self.a.astar("A", "C", heuristic=h, weight="w")
        self.assertEqual(path, ["A", "B", "C"])

    def test_degree_centrality(self):
        self.a.add_edges([("a", "b"), ("a", "c")])
        dc = self.a.degree_centrality()
        self.assertAlmostEqual(dc["a"], 1.0)
        self.assertAlmostEqual(dc["b"], 0.5)
        self.assertAlmostEqual(dc["c"], 0.5)

    def test_betweenness_centrality(self):
        # simple path a-b-c; b has highest betweenness
        self.a.add_edges([("a", "b"), ("b", "c")])
        bc = self.a.betweenness_centrality(normalized=True)
        self.assertGreater(bc["b"], bc["a"])
        self.assertGreater(bc["b"], bc["c"])

    def test_louvain_runs(self):
        self.a.add_edges([("a", "b"), ("b", "c"), ("c", "a"), ("d", "e")])
        comms = self.a.louvain(resolution=1.0, weight=None)
        self.assertTrue(isinstance(comms, list))
        self.assertTrue(all(isinstance(c, list) for c in comms))
        self.assertEqual(set(sum(comms, [])), {"a", "b", "c", "d", "e"})


if __name__ == "__main__":
    unittest.main()
