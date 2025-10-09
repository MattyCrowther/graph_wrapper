import unittest
from typing import Any, Iterable, Optional, Mapping, MutableMapping, Tuple, Hashable, Sequence
import sys

sys.path.insert(0,"..")
from graph import Graph, Node, Edge

NodeId = Hashable
EdgeTuple = Tuple[NodeId, NodeId]
EdgeAttrTuple = Tuple[NodeId, NodeId, Mapping[str, Any]]


class SimpleAdapter:
    def __init__(self, directed: bool = False):
        self._directed = directed
        self._nodes: dict[NodeId, dict[str, Any]] = {}
        self._adj: dict[NodeId, dict[NodeId, dict[str, Any]]] = {}

    def add_nodes(self, nodes: Iterable[NodeId]) -> None:
        for u in nodes:
            self._nodes.setdefault(u, {})
            self._adj.setdefault(u, {})

    def add_edges(self, edges):
        for e in edges:
            if len(e) == 2:
                u, v = e
                attrs = {}
            else:
                u, v, attrs = e
                attrs = dict(attrs)
            self.add_nodes([u, v])
            self._adj.setdefault(u, {}).setdefault(v, {}).update(attrs)
            if not self._directed:
                self._adj.setdefault(v, {}).setdefault(u, {}).update(attrs)


    def nodes(self) -> Iterable[NodeId]:
        return list(self._nodes.keys())

    def edges(self) -> Iterable[EdgeAttrTuple]:
        seen = set()
        out: list[EdgeAttrTuple] = []
        for u, nbrs in self._adj.items():
            for v, attrs in nbrs.items():
                if self._directed or (v, u) not in seen:
                    out.append((u, v, dict(attrs)))
                seen.add((u, v))
        return out

    def neighbors(self, u: NodeId) -> Iterable[NodeId]:
        return list(self._adj.get(u, {}).keys())

    def has_edge(self, u: NodeId, v: NodeId) -> bool:
        return v in self._adj.get(u, {})

    def number_of_nodes(self) -> int:
        return len(self._nodes)

    def number_of_edges(self) -> int:
        if self._directed:
            return sum(len(nbrs) for nbrs in self._adj.values())
        return len(list(self.edges()))

    def degree(self, u: NodeId) -> int:
        d = len(self._adj.get(u, {}))
        if self._directed:
            din = sum(1 for nbrs in self._adj.values() if u in nbrs)
            return d + din
        return d

    def is_directed(self) -> bool:
        return self._directed

    def get_node_data(self, u: NodeId) -> Mapping[str, Any]:
        return self._nodes.get(u, {})

    def set_node_data(self, u: NodeId, data: MutableMapping[str, Any], merge: bool = True) -> None:
        self.add_nodes([u])
        if merge:
            self._nodes[u].update(data)
        else:
            self._nodes[u] = dict(data)

    def get_edge_data(self, u: NodeId, v: NodeId) -> Optional[Mapping[str, Any]]:
        return self._adj.get(u, {}).get(v)

    def set_edge_data(self, u, v, data, merge: bool = True) -> None:
        self._nodes.setdefault(u, {})
        self._nodes.setdefault(v, {})
        self._adj.setdefault(u, {}).setdefault(v, {})
        if not self._directed:
            self._adj.setdefault(v, {}).setdefault(u, {})

        if merge:
            self._adj[u][v].update(data)
            if not self._directed:
                self._adj[v][u].update(data)
        else:
            self._adj[u][v] = dict(data)
            if not self._directed:
                self._adj[v][u] = dict(data)

    def remove_node(self, u: NodeId) -> None:
        if u in self._adj:
            del self._adj[u]
        for x in list(self._adj.keys()):
            self._adj[x].pop(u, None)
        self._nodes.pop(u, None)

    def remove_edge(self, u: NodeId, v: NodeId) -> None:
        self._adj.get(u, {}).pop(v, None)
        if not self._directed:
            self._adj.get(v, {}).pop(u, None)

    def clear(self) -> None:
        self._nodes.clear()
        self._adj.clear()

    def dijkstra(self, source: NodeId, target: NodeId, 
                 weight: Optional[str] = None) -> Optional[Sequence[NodeId]]:
        import heapq
        dist: dict[NodeId, float] = {source: 0.0}
        prev: dict[NodeId, Optional[NodeId]] = {source: None}
        pq: list[tuple[float, NodeId]] = [(0.0, source)]
        while pq:
            d, u = heapq.heappop(pq)
            if u == target:
                break
            if d != dist.get(u, float("inf")):
                continue
            for v in self.neighbors(u):
                w = 1.0
                if weight is not None:
                    w = float(self._adj[u][v].get(weight, 1.0))
                nd = d + w
                if nd < dist.get(v, float("inf")):
                    dist[v] = nd
                    prev[v] = u
                    heapq.heappush(pq, (nd, v))
        if target not in dist:
            return None
        path = []
        cur: Optional[NodeId] = target
        while cur is not None:
            path.append(cur)
            cur = prev[cur]
        return list(reversed(path))

    def degree_centrality(self) -> Mapping[NodeId, float]:
        n = self.number_of_nodes()
        if n <= 1:
            return {u: 0.0 for u in self.nodes()}
        norm = 1.0 / (n - 1)
        return {u: self.degree(u) * norm for u in self.nodes()}

    def louvain(self, resolution: float = 1.0, weight: Optional[str] = None):
        return [list(self.nodes())]


class TestGraph(unittest.TestCase):
    def setUp(self):
        self.adapter = SimpleAdapter(directed=False)
        self.g = Graph(adapter=self.adapter)

    def test_add_and_counts(self):
        self.g.add_nodes([Node("a"), "b"])
        self.g.add_edges([Edge("a", "b", {"w": 2})])
        self.assertEqual(self.g.number_of_nodes(), 2)
        self.assertEqual(self.g.number_of_edges(), 1)

    def test_neighbors_and_has_edge(self):
        self.g.add_edges([("a", "b"), ("b", "c")])
        nbrs_a = set(self.g.neighbors("a"))
        self.assertEqual(nbrs_a, {"b"})
        self.assertTrue(self.g.has_edge("a", "b"))
        self.assertFalse(self.g.has_edge("a", "c"))

    def test_degree_and_directed_flag(self):
        self.g.add_edges([("a", "b"), ("a", "c")])
        self.assertEqual(self.g.degree("a"), 2)
        self.assertFalse(self.g.is_directed())

    def test_attributes_read_write_merge(self):
        self.g.add_nodes(["x"])
        self.g.set_node_data("x", {"color": "red"})
        self.g.set_node_data("x", {"size": 3})
        d = dict(self.g.get_node_data("x"))
        self.assertEqual(d, {"color": "red", "size": 3})

        self.g.add_edges([("x", "y")])
        self.g.set_edge_data("x", "y", {"w": 1})
        self.g.set_edge_data("x", "y", {"cap": 5})
        ed = dict(self.g.get_edge_data("x", "y"))
        self.assertEqual(ed, {"w": 1, "cap": 5})

    def test_remove_edge_and_node(self):
        self.g.add_edges([("a", "b"), ("b", "c")])
        self.g.remove_edge("a", "b")
        self.assertFalse(self.g.has_edge("a", "b"))
        self.g.remove_node("b")
        self.assertNotIn("b", set(self.g.nodes()))
        self.assertFalse(self.g.has_edge("b", "c"))

    def test_clear(self):
        self.g.add_edges([("a", "b"), ("b", "c")])
        self.g.clear()
        self.assertEqual(self.g.number_of_nodes(), 0)
        self.assertEqual(self.g.number_of_edges(), 0)

    def test_edges_normalization(self):
        self.g.add_edges([Edge("a", "b", {"w": 2}), ("b", "c")])
        es = list(self.g.edges())
        self.assertTrue(all(len(e) == 3 for e in es))
        ab = [e for e in es if {e[0], e[1]} == {"a", "b"}][0]
        self.assertEqual(dict(ab[2]).get("w"), 2)

    def test_paths_namespace_dijkstra(self):
        self.g.add_edges([("s", "a"), ("a", "t"), ("s", "t")])
        path = self.g.paths.dijkstra("s", "t")
        self.assertEqual(path, ["s", "t"])

    def test_centrality_namespace_degree(self):
        self.g.add_edges([("a", "b"), ("a", "c")])
        dc = self.g.centrality.degree()
        self.assertAlmostEqual(dc["a"], 1.0)
        self.assertAlmostEqual(dc["b"], 0.5)
        self.assertAlmostEqual(dc["c"], 0.5)

    def test_communities_namespace_louvain(self):
        self.g.add_edges([("a", "b"), ("b", "c"), ("c", "a")])
        comms = self.g.communities.louvain()
        self.assertEqual(len(comms), 1)
        self.assertEqual(set(comms[0]), {"a", "b", "c"})

    def test_directed_adapter_behavior(self):
        dg = Graph(adapter=SimpleAdapter(directed=True))
        dg.add_edges([("u", "v")])
        self.assertTrue(dg.is_directed())
        self.assertTrue(dg.has_edge("u", "v"))
        self.assertFalse(dg.has_edge("v", "u"))
        self.assertEqual(dg.degree("u"), 1)
        self.assertEqual(dg.degree("v"), 1)


if __name__ == "__main__":
    unittest.main()
