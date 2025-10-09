from __future__ import annotations
from typing import Any, Iterable, Optional, Sequence, Mapping, Tuple, Hashable, Callable, MutableMapping

NodeId = Hashable
Edge = Tuple[NodeId, NodeId]
EdgeAttr = Tuple[NodeId, NodeId, Mapping[str, Any]]


class RXAdapter:
    """Rustworkx-backed adapter implementing the minimal Adapter contract."""

    def __init__(self, directed: bool = False):
        """
        Parameters
        ----------
        directed : bool, optional
            If True, construct a directed graph (PyDiGraph). Otherwise PyGraph.
        """
        import rustworkx as rx
        self._rx = rx
        self._directed = bool(directed)
        self.G = rx.PyDiGraph() if self._directed else rx.PyGraph()
        self._node_index: dict[NodeId, int] = {}
        self._node_attrs: dict[NodeId, dict[str, Any]] = {}

    def _ensure_node(self, u: NodeId) -> int:
        """
        Ensure node `u` exists in the graph.

        If `u` is already present, return its internal index.
        Otherwise, add it to the underlying rustworkx graph,
        update internal mappings, and return the new index.

        Parameters
        ----------
        u : Hashable
            Node identifier.

        Returns
        -------
        int
            Internal integer index of the node in rustworkx.
        """
        idx = self._node_index.get(u)
        if idx is not None:
            return idx

        idx = self.G.add_node(u)
        self._node_index[u] = idx
        self._node_attrs.setdefault(u, {})
        return idx

    def add_nodes(self, nodes: Iterable[NodeId]) -> None:
        """
        Add a collection of nodes to the graph.

        Each element of `nodes` must be a valid node identifier.
        Addition is idempotent: existing nodes are not duplicated.
        Internal indices and attribute stores are initialized on first insert.

        Parameters
        ----------
        nodes : Iterable[Hashable]
            Node identifiers to add.
        """
        for u in nodes:
            self._ensure_node(u)


    def add_edges(self, edges: Iterable[Edge] | Iterable[EdgeAttr]) -> None:
        """
        Add a collection of edges to the graph.

        Each element may be a 2-tuple (u, v) or a 3-tuple (u, v, attr_dict).
        Missing endpoint nodes are created automatically.
        For backends without multigraph support (rustworkx PyGraph/PyDiGraph),
        repeated additions between the same endpoints overwrite the payload.

        Parameters
        ----------
        edges : Iterable[tuple]
            Edge tuples to add.
        """
        for e in edges:
            if len(e) == 2:
                u, v = e  # type: ignore[misc]
                attrs: dict[str, Any] = {}
            else:
                u, v, attrs = e  # type: ignore[misc]
                attrs = dict(attrs)

            ui = self._ensure_node(u)
            vi = self._ensure_node(v)
            self.G.add_edge(ui, vi, attrs)


    def nodes(self) -> Iterable[NodeId]:
        """
        Return an iterable of all node identifiers in the graph.

        The order reflects insertion order of identifiers and is deterministic
        for a fixed graph state.

        Returns
        -------
        Iterable[Hashable]
            Node identifiers.
        """
        return list(self._node_index.keys())


    def edges(self) -> Iterable[EdgeAttr]:
        """
        Return an iterable of all edges as 3-tuples (u, v, attr_dict).

        The attribute mapping is always present, possibly empty.
        For directed graphs, edges are reported with direction (u → v).
        The order is deterministic for a fixed graph state.

        Returns
        -------
        Iterable[tuple]
            Triples (u, v, attrs) with user-facing node identifiers.
        """
        out: list[EdgeAttr] = []
        for u_idx, v_idx, data in self.G.weighted_edge_list():
            u = self.G[u_idx]
            v = self.G[v_idx]
            attrs = dict(data) if isinstance(data, dict) else {}
            out.append((u, v, attrs))

        out.sort(key=lambda t: (t[0], t[1]))
        return out
    
    def neighbors(self, u: NodeId) -> Iterable[NodeId]:
        """
        Return an iterable of node identifiers adjacent to node `u`.

        For directed graphs, this yields successors of `u`.
        If `u` does not exist, an empty iterable is returned.

        Parameters
        ----------
        u : Hashable
            Node identifier.

        Returns
        -------
        Iterable[Hashable]
            Adjacent node identifiers.
        """
        ui = self._node_index.get(u)
        if ui is None:
            return []

        out: list[NodeId] = []
        for vi in self.G.neighbors(ui):
            out.append(self.G[vi])
        return out


    def has_edge(self, u: NodeId, v: NodeId) -> bool:
        """
        Return True if an edge exists between nodes `u` and `v`.

        For directed graphs, this checks the edge direction (u → v).

        Parameters
        ----------
        u, v : Hashable
            Endpoints to test.

        Returns
        -------
        bool
            True if edge (u, v) exists, else False.
        """
        ui = self._node_index.get(u)
        vi = self._node_index.get(v)
        if ui is None or vi is None:
            return False
        return self.G.has_edge(ui, vi)


    def number_of_nodes(self) -> int:
        """
        Return the total number of nodes currently in the graph.

        Returns
        -------
        int
            Node count.
        """
        return self.G.num_nodes()


    def number_of_edges(self) -> int:
        """
        Return the total number of edges currently in the graph.

        For undirected graphs, each undirected edge is counted once.
        For multigraphs, parallel edges must each contribute one to the count.

        Returns
        -------
        int
            Edge count.
        """
        return self.G.num_edges()
    
    def degree(self, u: NodeId) -> int:
        """
        Return the degree of node `u`.

        In undirected graphs, this equals the number of incident edges.
        In directed graphs, this returns the sum of out-degree and in-degree.

        Parameters
        ----------
        u : Hashable
            Node identifier.

        Returns
        -------
        int
            Degree of `u`. Returns 0 if the node is not present.
        """
        ui = self._node_index.get(u)
        if ui is None:
            return 0

        if self._directed:
            return len(self.G.neighbors(ui)) + len(self.G.predecessors(ui))
        else:
            return len(self.G.neighbors(ui))


    def is_directed(self) -> bool:
        """
        Return True if the graph is directed, otherwise False.

        Returns
        -------
        bool
            True for directed graphs; False for undirected graphs.
        """
        return self._directed


    def get_node_data(self, u: NodeId) -> Mapping[str, Any]:
        """
        Return a mapping of all attributes associated with node `u`.

        If no attributes exist, an empty mapping is returned.
        If the node does not exist, an empty mapping is returned to keep
        behavior consistent within this adapter.

        Parameters
        ----------
        u : Hashable
            Node identifier.

        Returns
        -------
        Mapping[str, Any]
            Attribute mapping for node `u` (possibly empty).
        """
        attrs = self._node_attrs.get(u)
        if attrs is None:
            return {}
        return attrs


    def set_node_data(self, u: NodeId, data: MutableMapping[str, Any], merge: bool = True) -> None:
        """
        Set or update attributes for node `u`.

        Nodes not already present are created automatically.

        Parameters
        ----------
        u : Hashable
            Node identifier.
        data : MutableMapping[str, Any]
            Attributes to assign.
        merge : bool, optional
            If True, update the existing mapping. If False, replace it with
            a shallow copy of `data`. Defaults to True.
        """
        self._ensure_node(u)

        if merge:
            self._node_attrs[u].update(data)
        else:
            self._node_attrs[u] = dict(data)

    def get_edge_data(self, u: NodeId, v: NodeId) -> Optional[Mapping[str, Any]]:
        """
        Return the attribute mapping for edge (u, v).

        If the edge does not exist, return None. For graphs that may contain
        parallel edges, the attributes of the first encountered (u, v) edge
        are returned.

        Parameters
        ----------
        u, v : Hashable
            Endpoints of the edge.

        Returns
        -------
        Optional[Mapping[str, Any]]
            Mapping of edge attributes, or None if absent.
        """
        ui = self._node_index.get(u)
        vi = self._node_index.get(v)
        if ui is None or vi is None:
            return None

        # Scan edges to find the first (ui, vi)
        for a, b, data in self.G.weighted_edge_list():
            if a == ui and b == vi:
                return data if isinstance(data, dict) else {}

        return None

    def set_edge_data(self, u: NodeId, v: NodeId, data: MutableMapping[str, Any], merge: bool = True) -> None:
        """
        Set or update attributes for edge (u, v).

        If `merge=True`, update existing attributes; if `merge=False`, replace them.
        If the edge does not exist, it is created automatically.
        For graphs that may contain parallel edges, only one (u, v) edge
        is updated (the first encountered).

        Parameters
        ----------
        u, v : Hashable
            Endpoints of the edge.
        data : MutableMapping[str, Any]
            Attributes to assign.
        merge : bool, optional
            Merge or replace behavior. Defaults to True.
        """
        ui = self._ensure_node(u)
        vi = self._ensure_node(v)

        # Try to find an existing (ui, vi) edge
        existing_payload: Optional[dict[str, Any]] = None
        for a, b, payload in self.G.weighted_edge_list():
            if a == ui and b == vi:
                existing_payload = dict(payload) if isinstance(payload, dict) else {}
                break

        if existing_payload is None:
            # No edge; create with provided data
            self.G.add_edge(ui, vi, dict(data))
            return

        # Merge or replace
        new_attrs = existing_payload if merge else {}
        new_attrs.update(data)

        # Overwrite one edge's payload by removing a single (ui, vi) edge then re-adding
        # (rustworkx does not expose per-edge keys on PyGraph/PyDiGraph)
        if self.G.has_edge(ui, vi):
            self.G.remove_edge(ui, vi)
        self.G.add_edge(ui, vi, new_attrs)

    def remove_node(self, u: NodeId) -> None:
        """
        Remove node `u` and all incident edges from the graph.

        If the node does not exist, no operation is performed.

        Parameters
        ----------
        u : Hashable
            Node identifier to remove.
        """
        ui = self._node_index.pop(u, None)
        self._node_attrs.pop(u, None)
        if ui is not None:
            self.G.remove_node(ui)


    def remove_edge(self, u: NodeId, v: NodeId) -> None:
        """
        Remove the edge (u, v) from the graph.

        If the edge does not exist, no operation is performed.
        For multigraph-like behavior (multiple (u, v) edges), all such edges
        are removed to satisfy the interface contract.

        Parameters
        ----------
        u, v : Hashable
            Endpoints of the edge to remove.
        """
        ui = self._node_index.get(u)
        vi = self._node_index.get(v)
        if ui is None or vi is None:
            return

        # Remove all parallel edges between (ui, vi)
        while self.G.has_edge(ui, vi):
            self.G.remove_edge(ui, vi)

    def clear(self) -> None:
        """
        Remove all nodes and edges, resetting the graph to an empty state.

        After completion the adapter contains a fresh rustworkx graph and
        cleared index/attribute mappings.
        """
        # Reinitialize the underlying graph to drop internal indices cleanly
        if self._directed:
            self.G = self._rx.PyDiGraph()
        else:
            self.G = self._rx.PyGraph()

        self._node_index.clear()
        self._node_attrs.clear()

    def bfs_shortest_path(self, source: NodeId, target: NodeId) -> Optional[Sequence[NodeId]]:
        """
        Compute the shortest path between `source` and `target` using breadth-first search.

        This treats all edges as unweighted. If no path exists, returns None.
        The returned sequence includes both endpoints and represents the minimal-hop path.

        Parameters
        ----------
        source : Hashable
            Start node identifier.
        target : Hashable
            Goal node identifier.

        Returns
        -------
        Optional[Sequence[Hashable]]
            Minimal-hop path from `source` to `target`, or None if unreachable.
        """
        # Use Dijkstra with unit weights to match BFS shortest hops semantics.
        return self.dijkstra(source, target, weight=None)
    
    def dijkstra(self, source: NodeId, target: NodeId, weight: Optional[str] = None) -> Optional[Sequence[NodeId]]:
        """
        Compute the shortest path between `source` and `target` using Dijkstra’s algorithm.

        Edge weights are taken from the attribute named by `weight`. If `weight` is None,
        all edges are assumed to have weight 1. If no path exists, returns None.
        The returned sequence includes both endpoints and represents the minimum total weight path.

        Parameters
        ----------
        source : Hashable
            Start node identifier.
        target : Hashable
            Goal node identifier.
        weight : str, optional
            Edge attribute key providing nonnegative weights. If None, unweighted.

        Returns
        -------
        Optional[Sequence[Hashable]]
            Minimum-cost path from `source` to `target`, or None if unreachable.
        """
        si = self._node_index.get(source)
        ti = self._node_index.get(target)
        if si is None or ti is None:
            return None

        cost = (lambda d: float(d.get(weight, 1.0))) if weight else None
        # target must be an index, not a predicate
        paths = self._rx.dijkstra_shortest_paths(self.G, si, ti, weight_fn=cost)
        if not paths or ti not in paths:
            return None
        return [self.G[i] for i in paths[ti]]

    def astar(
        self,
        source: NodeId,
        target: NodeId,
        heuristic: Optional[Callable[[NodeId, NodeId], float]] = None,
        weight: Optional[str] = None,
    ) -> Optional[Sequence[NodeId]]:
        if not hasattr(self._rx, "astar_shortest_path"):
            raise NotImplementedError("rustworkx.astar_shortest_path not available.")

        si = self._node_index.get(source)
        ti = self._node_index.get(target)
        if si is None or ti is None:
            return None

        goal_fn = lambda i: i == ti  # rustworkx passes node index

        def edge_cost_fn(*args):
            # rustworkx may call with (data) or (u_idx, v_idx, data)
            data = args[0] if len(args) == 1 else args[-1]
            if weight is None:
                return 1.0
            return float(data.get(weight, 1.0)) if isinstance(data, dict) else 1.0

        def estimate_cost_fn(*args):
            # usually (i), but accept payload too
            n = args[0]
            uid = self.G[n] if isinstance(n, int) else n
            tgt = self.G[ti]
            if heuristic is None:
                return 0.0
            return float(heuristic(uid, tgt))

        try:
            path_idx = self._rx.astar_shortest_path(self.G, si, goal_fn, edge_cost_fn, estimate_cost_fn)
        except Exception as e:
            # rustworkx.NoPathFound or callback signature issues -> no path
            return None

        if path_idx is None:
            return None
        return [self.G[i] for i in path_idx]



    def degree_centrality(self) -> Mapping[NodeId, float]:
        """
        Compute degree centrality for all nodes.

        Degree centrality is defined as C_D(v) = degree(v) / (n - 1).

        Returns
        -------
        Mapping[Hashable, float]
            Degree centrality scores for each node identifier.
        """
        scores = self._rx.degree_centrality(self.G)
        # rustworkx returns Mapping[int, float]; map indices → user ids
        return {self.G[i]: float(s) for i, s in scores.items()}
    
    def betweenness_centrality(self, normalized: bool = True, weight: Optional[str] = None) -> Mapping[NodeId, float]:
        """
        Compute betweenness centrality for all nodes.

        If `normalized` is True, values are scaled to [0, 1].
        If `weight` is provided, edge weights are treated as distances.

        Parameters
        ----------
        normalized : bool, optional
            Normalize scores to [0, 1]. Default True.
        weight : str, optional
            Edge attribute key to read nonnegative weights from. If None, unweighted.

        Returns
        -------
        Mapping[Hashable, float]
            Mapping from node identifier to betweenness score.
        """
        cost = (lambda d: float(d.get(weight, 1.0))) if weight else None
        try:
            scores = self._rx.betweenness_centrality(self.G, normalized=normalized, weight_fn=cost)
        except TypeError:
            # Older rustworkx without weight support
            scores = self._rx.betweenness_centrality(self.G, normalized=normalized)
        return {self.G[i]: float(s) for i, s in scores.items()}


    def louvain(self, resolution: float = 1.0, weight: Optional[str] = None):
        """
        Detect communities via Louvain modularity optimization.

        Parameters
        ----------
        resolution : float, optional
            Modularity resolution parameter γ. Default 1.0.
        weight : str, optional
            Edge attribute name for weights. If None, unweighted modularity is used.

        Returns
        -------
        list[list[Hashable]]
            List of communities, each as a list of node identifiers.

        Raises
        ------
        NotImplementedError
            If rustworkx does not provide Louvain on this version.
        """
        if not hasattr(self._rx, "louvain_communities"):
            raise NotImplementedError("rustworkx.louvain_communities not available in this environment.")

        def weight_fn(data: Mapping[str, Any]) -> float:
            if weight is None:
                return 1.0
            return float(data.get(weight, 1.0))

        comms_idx = self._rx.louvain_communities(self.G, weight_fn=weight_fn, resolution=resolution)
        # rustworkx returns list[set[int]] or list[list[int]] depending on version
        return [[self.G[i] for i in community] for community in comms_idx]

