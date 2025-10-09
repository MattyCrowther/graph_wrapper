import unittest
from typing import Any, Mapping
import sys
import os

sys.path.insert(0,os.path.join("..",".."))

from interfaces.networkx_adapter import NXAdapter

class TestNXAdapter(unittest.TestCase):

    def setUp(self):
        self.a = NXAdapter(directed=False)

    def test_add_nodes_and_counts(self):
        self.a.add_nodes(["a", "b"])
        self.assertEqual(self.a.number_of_nodes(), 2)
        self.assertEqual(set(self.a.nodes()), {"a", "b"})

    def test_add_edges_and_edges_iter(self):
        self.a.add_edges([("a", "b"), ("b", "c"), (("c", "d", {"w": 2}))])
        es = list(self.a.edges())
        self.assertEqual(self.a.number_of_edges(), 3)
        self.assertTrue(all(len(e) == 3 for e in es))

    def test_multigraph_edges(self):
        mg = NXAdapter(directed=False, multigraph=True)
        mg.add_edges([("u", "v"), ("u", "v"), ("v", "w")])
        self.assertEqual(mg.number_of_edges(), 3)
        self.assertEqual(len(list(mg.edges())), 3)

    

    def test_neighbors_and_has_edge(self):
        self.a.add_edges([("a", "b"), ("b", "c")])
        self.assertEqual(set(self.a.neighbors("a")), {"b"})
        self.assertTrue(self.a.has_edge("a", "b"))
        self.assertFalse(self.a.has_edge("a", "c"))

    def test_degree_and_directed_flag(self):
        dg = NXAdapter(directed=True)
        dg.add_edges([("x", "y"), ("x", "z")])
        self.assertTrue(dg.is_directed())
        self.assertEqual(dg.degree("x"), 2)
        self.assertEqual(dg.degree("y"), 1)

    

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
        ed: Mapping[str, Any] = self.a.get_edge_data("a", "b")
        self.assertEqual(dict(ed), {"w": 1, "cap": 5})

        self.a.set_edge_data("a", "b", {"x": 1}, merge=False)
        ed2: Mapping[str, Any] = self.a.get_edge_data("a", "b")
        self.assertEqual(dict(ed2), {"x": 1})

    def test_multigraph_edge_attr_first_key_behavior(self):
        mg = NXAdapter(directed=False, multigraph=True)
        mg.add_edges([("u", "v", {"k": 1}), ("u", "v", {"k": 2})])
        ed = mg.get_edge_data("u", "v")
        self.assertIn("k", ed)

    

    def test_remove_edge_and_node_and_clear(self):
        self.a.add_edges([("a", "b"), ("b", "c")])
        self.a.remove_edge("a", "b")
        self.assertFalse(self.a.has_edge("a", "b"))

        self.a.remove_node("b")
        self.assertNotIn("b", set(self.a.nodes()))
        self.assertFalse(self.a.has_edge("b", "c"))

        self.a.clear()
        self.assertEqual(self.a.number_of_nodes(), 0)
        self.assertEqual(self.a.number_of_edges(), 0)

    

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

    def test_astar_zeros_heuristic(self):
        
        self.a.add_edges([
            ("A", "B", {"w": 1}),
            ("B", "C", {"w": 1}),
            ("A", "C", {"w": 3}),
        ])
        path = self.a.astar("A", "C", heuristic=lambda u, v: 0.0, weight="w")
        self.assertEqual(path, ["A", "B", "C"])

    def test_louvain_runs(self):
        self.a.add_edges([("a", "b"), ("b", "c"), ("c", "a"), ("d", "e")])
        comms = self.a.louvain(resolution=1.0, weight=None)
        self.assertTrue(isinstance(comms, list))
        self.assertTrue(all(isinstance(c, list) for c in comms))
        self.assertEqual(set(sum(comms, [])), {"a", "b", "c", "d", "e"})


if __name__ == "__main__":
    unittest.main()
