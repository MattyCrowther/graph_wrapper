from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Iterable, Optional, Sequence, Mapping, MutableMapping, Tuple, Hashable

from interfaces.adapter import Adapter

NodeId = Hashable
EdgeTuple = Tuple[NodeId, NodeId]
EdgeAttrTuple = Tuple[NodeId, NodeId, Mapping[str, Any]]

@dataclass(frozen=True)
class Node:
    id: NodeId
    data: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class Edge:
    u: NodeId
    v: NodeId
    data: Mapping[str, Any] | None = None

class Graph:
    def __init__(self, adapter: Optional[Adapter] = None, 
                 backend: str = "networkx", **opts):
        if adapter is None:
            if backend == "networkx":
                from interfaces.networkx_adapter import NXAdapter
                adapter = NXAdapter(**opts)
            elif backend in ("rustworkx", "retworkx"):
                from interfaces.rustworkx_adapter import RXAdapter
                adapter = RXAdapter(**opts)
            else:
                raise ValueError(f"Unknown backend: {backend}")

        self._a = adapter
        self.paths = _Paths(self._a)
        self.centrality = _Centrality(self._a)
        self.communities = _Communities(self._a)

    @staticmethod
    def _norm_nodes(nodes: Iterable[NodeId | Node]) -> Iterable[NodeId]:
        for n in nodes:
            yield n.id if isinstance(n, Node) else n

    @staticmethod
    def _norm_edges(edges: Iterable[Edge | EdgeTuple | EdgeAttrTuple]) -> Iterable[EdgeTuple | EdgeAttrTuple]:
        for e in edges:
            if isinstance(e, Edge):
                yield (e.u, e.v, e.data) if e.data is not None else (e.u, e.v)
            else:
                yield e

    def add_nodes(self, nodes: Iterable[NodeId | Node]) -> None:
        self._a.add_nodes(self._norm_nodes(nodes))

    def add_edges(self, edges: Iterable[Edge | EdgeTuple | EdgeAttrTuple]) -> None:
        self._a.add_edges(self._norm_edges(edges))

    def nodes(self) -> Iterable[NodeId]:
        return self._a.nodes()

    def edges(self) -> Iterable[EdgeAttrTuple]:
        return self._a.edges()

    def neighbors(self, u: NodeId | Node) -> Iterable[NodeId]:
        uid = u.id if isinstance(u, Node) else u
        return self._a.neighbors(uid)

    def has_edge(self, u: NodeId | Node, v: NodeId | Node) -> bool:
        uid = u.id if isinstance(u, Node) else u
        vid = v.id if isinstance(v, Node) else v
        return self._a.has_edge(uid, vid)

    def number_of_nodes(self) -> int:
        return self._a.number_of_nodes()

    def number_of_edges(self) -> int:
        return self._a.number_of_edges()

    def degree(self, u: NodeId | Node) -> int:
        uid = u.id if isinstance(u, Node) else u
        return self._a.degree(uid)

    def is_directed(self) -> bool:
        return self._a.is_directed()

    def get_node_data(self, u: NodeId | Node) -> Mapping[str, Any]:
        uid = u.id if isinstance(u, Node) else u
        return self._a.get_node_data(uid)

    def set_node_data(self, u: NodeId | Node, 
                      data: MutableMapping[str, Any], 
                      merge: bool = True) -> None:
        uid = u.id if isinstance(u, Node) else u
        self._a.set_node_data(uid, data, merge=merge)

    def get_edge_data(self, u: NodeId | Node, 
                      v: NodeId | Node) -> Optional[Mapping[str, Any]]:
        uid = u.id if isinstance(u, Node) else u
        vid = v.id if isinstance(v, Node) else v
        return self._a.get_edge_data(uid, vid)

    def set_edge_data(self, u: NodeId | Node, v: NodeId | Node, 
                      data: MutableMapping[str, Any], 
                      merge: bool = True) -> None:
        uid = u.id if isinstance(u, Node) else u
        vid = v.id if isinstance(v, Node) else v
        self._a.set_edge_data(uid, vid, data, merge=merge)

    def remove_node(self, u: NodeId | Node) -> None:
        uid = u.id if isinstance(u, Node) else u
        self._a.remove_node(uid)

    def remove_edge(self, u: NodeId | Node, v: NodeId | Node) -> None:
        uid = u.id if isinstance(u, Node) else u
        vid = v.id if isinstance(v, Node) else v
        self._a.remove_edge(uid, vid)

    def clear(self) -> None:
        self._a.clear()


class _Paths:
    def __init__(self, a):
        self._a = a

    def dijkstra(self, source: NodeId, target: NodeId, 
                 weight: Optional[str] = None) -> Optional[Sequence[NodeId]]:
        impl = getattr(self._a, "dijkstra", None) or getattr(self._a, "shortest_path", None)
        if not callable(impl):
            raise NotImplementedError("Adapter has no dijkstra or shortest_path.")
        return impl(source, target, weight)

    def bfs_shortest_path(self, source: NodeId, target: NodeId) -> Optional[Sequence[NodeId]]:
        impl = getattr(self._a, "bfs_shortest_path", None)
        if not callable(impl):
            raise NotImplementedError("Adapter has no bfs_shortest_path.")
        return impl(source, target)

    def astar(self, source: NodeId, target: NodeId, heuristic=None, weight: Optional[str] = None):
        impl = getattr(self._a, "astar", None)
        if not callable(impl):
            raise NotImplementedError("Adapter has no astar.")
        return impl(source, target, heuristic=heuristic, weight=weight)

class _Centrality:
    def __init__(self, a):
        self._a = a

    def degree(self):
        impl = getattr(self._a, "degree_centrality", None)
        if not callable(impl):
            raise NotImplementedError("Adapter has no degree_centrality.")
        return impl()

    def betweenness(self, normalized: bool = True, weight: Optional[str] = None):
        impl = getattr(self._a, "betweenness_centrality", None)
        if not callable(impl):
            raise NotImplementedError("Adapter has no betweenness_centrality.")
        return impl(normalized=normalized, weight=weight)


class _Communities:
    def __init__(self, a):
        self._a = a

    def louvain(self, resolution: float = 1.0, weight: Optional[str] = None):
        impl = getattr(self._a, "louvain", None)
        if not callable(impl):
            raise NotImplementedError("Adapter has no louvain.")
        return impl(resolution=resolution, weight=weight)
