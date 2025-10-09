import unittest
import sys
import os

sys.path.insert(0,"..")
sys.path.insert(0,os.path.join("..",".."))

from graph import Graph, Node, Edge

class TestGraphWithNetworkXBackend(unittest.TestCase):

    def setUp(self):
        self.g = Graph(backend="networkx")

    def test_add_and_counts(self):
        self.g.add_nodes([Node("a"), "b", "c"])
        self.g.add_edges([Edge("a", "b", {"w": 2}), ("b", "c")])
        self.assertEqual(self.g.number_of_nodes(), 3)
        self.assertEqual(self.g.number_of_edges(), 2)

    def test_neighbors_and_has_edge(self):
        self.g.add_edges([("a", "b"), ("b", "c")])
        self.assertEqual(set(self.g.neighbors("a")), {"b"})
        self.assertTrue(self.g.has_edge("a", "b"))
        self.assertFalse(self.g.has_edge("a", "c"))

    def test_degree_and_directed_flag(self):
        g2 = Graph(backend="networkx", directed=True)
        g2.add_edges([("u", "v"), ("u", "w")])
        self.assertTrue(g2.is_directed())
        self.assertEqual(g2.degree("u"), 2)
        self.assertFalse(g2.has_edge("v", "u"))

    def test_attributes_read_write_merge(self):
        self.g.add_nodes(["x"])
        self.g.set_node_data("x", {"color": "red"})
        self.g.set_node_data("x", {"size": 3})
        nd = dict(self.g.get_node_data("x"))
        self.assertEqual(nd, {"color": "red", "size": 3})

        self.g.add_edges([("x", "y")])
        self.g.set_edge_data("x", "y", {"w": 1})
        self.g.set_edge_data("x", "y", {"cap": 5})
        ed = dict(self.g.get_edge_data("x", "y"))
        self.assertEqual(ed, {"w": 1, "cap": 5})

    def test_edges_normalization(self):
        self.g.add_edges([Edge("a", "b", {"w": 2}), ("b", "c")])
        es = list(self.g.edges())
        self.assertTrue(all(len(e) == 3 for e in es))
        ab = [e for e in es if {e[0], e[1]} == {"a", "b"}][0]
        self.assertEqual(dict(ab[2]).get("w"), 2)

    def test_paths_namespace_dijkstra_unweighted(self):
        self.g.add_edges([("s", "a"), ("a", "t"), ("s", "t")])
        path = self.g.paths.dijkstra("s", "t")
        self.assertEqual(path, ["s", "t"])

    def test_paths_namespace_dijkstra_weighted(self):
        self.g.add_edges([
            Edge("s", "a", {"w": 10}),
            Edge("s", "t", {"w": 2}),
            Edge("t", "a", {"w": 1}),
        ])
        path = self.g.paths.dijkstra("s", "a", weight="w")
        self.assertEqual(path, ["s", "t", "a"])

    def test_clear(self):
        self.g.add_edges([("a", "b"), ("b", "c")])
        self.g.clear()
        self.assertEqual(self.g.number_of_nodes(), 0)
        self.assertEqual(self.g.number_of_edges(), 0)


if __name__ == "__main__":
    unittest.main()
