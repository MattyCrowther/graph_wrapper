from __future__ import annotations
from typing import Any, Iterable, Optional, Mapping, MutableMapping, Tuple, Hashable, Sequence, Callable

NodeId = Hashable
Edge = Tuple[NodeId, NodeId]
EdgeAttr = Tuple[NodeId, NodeId, Mapping[str, Any]]


class NXAdapter:
    """Adapter providing a NetworkX-backed implementation of the Adapter protocol."""

    def __init__(self, directed: bool = False, multigraph: bool = False):
        """
        Initialize a NetworkX adapter instance.

        Parameters
        ----------
        directed : bool, optional
            If True, use a directed graph class (DiGraph or MultiDiGraph).
            Defaults to False.
        multigraph : bool, optional
            If True, allow multiple edges between the same pair of nodes.
            Defaults to False.
        """
        import networkx as nx
        self._nx = nx
        self._is_multi = bool(multigraph)

        if multigraph:
            self.G = nx.MultiDiGraph() if directed else nx.MultiGraph()
        else:
            self.G = nx.DiGraph() if directed else nx.Graph()

    

    def add_nodes(self, nodes: Iterable[NodeId]) -> None:
        """
        Add multiple nodes to the underlying NetworkX graph.

        Parameters
        ----------
        nodes : Iterable[Hashable]
            Iterable of node identifiers to be added. Existing nodes
            will be ignored silently.
        """
        self.G.add_nodes_from(nodes)

    

    def add_edges(self, edges: Iterable[Edge] | Iterable[EdgeAttr]) -> None:
        """
        Add multiple edges to the graph.

        Parameters
        ----------
        edges : Iterable[tuple]
            Each element must be either:
                - (u, v) for an unweighted edge, or
                - (u, v, attr_dict) for an edge with attributes.

        Notes
        -----
        Missing endpoint nodes are created automatically. For non-multigraphs,
        duplicate edges overwrite previous attributes.
        """
        for e in edges:
            if len(e) == 2:
                u, v = e
                self.G.add_edge(u, v)
            else:
                u, v, attrs = e
                self.G.add_edge(u, v, **dict(attrs))

    

    def nodes(self) -> Iterable[NodeId]:
        """
        Return all node identifiers in the graph.

        Returns
        -------
        Iterable[Hashable]
            A list-like iterable of node identifiers currently present.
        """
        return list(self.G.nodes())

    

    def edges(self) -> Iterable[EdgeAttr]:
        """
        Return all edges in the graph.

        Returns
        -------
        Iterable[tuple]
            Iterable of (u, v, attr_dict) tuples describing each edge.
            For multigraphs, each parallel edge is included separately.
        """
        if self._is_multi:
            out: list[EdgeAttr] = []
            for u, v, k, d in self.G.edges(keys=True, data=True):
                out.append((u, v, dict(d)))
            return out
        else:
            out: list[EdgeAttr] = []
            for u, v, d in self.G.edges(data=True):
                out.append((u, v, dict(d)))
            return out

    

    def neighbors(self, u: NodeId) -> Iterable[NodeId]:
        """
        Return the neighbors of node `u`.

        Parameters
        ----------
        u : Hashable
            Node identifier.

        Returns
        -------
        Iterable[Hashable]
            Neighboring node identifiers.

        Raises
        ------
        KeyError
            If `u` is not present in the graph.
        """
        return list(self.G.neighbors(u))

    

    def has_edge(self, u: NodeId, v: NodeId) -> bool:
        """
        Test whether an edge exists between two nodes.

        Parameters
        ----------
        u, v : Hashable
            Endpoints of the potential edge.

        Returns
        -------
        bool
            True if an edge between `u` and `v` exists, else False.
        """
        return self.G.has_edge(u, v)

    

    def number_of_nodes(self) -> int:
        """
        Return the total number of nodes.

        Returns
        -------
        int
            Count of nodes in the graph.
        """
        return self.G.number_of_nodes()

    

    def number_of_edges(self) -> int:
        """
        Return the total number of edges.

        Returns
        -------
        int
            Count of edges in the graph. For multigraphs, each parallel
            edge counts separately.
        """
        return self.G.number_of_edges()

    

    def degree(self, u: NodeId) -> int:
        """
        Return the degree of node `u`.

        Parameters
        ----------
        u : Hashable
            Node identifier.

        Returns
        -------
        int
            Number of incident edges (for directed graphs, in- plus out-degree).

        Raises
        ------
        KeyError
            If `u` is not a valid node.
        """
        return int(self.G.degree[u])

    

    def is_directed(self) -> bool:
        """
        Indicate whether the graph is directed.

        Returns
        -------
        bool
            True if the graph is directed; otherwise False.
        """
        return self.G.is_directed()

    

    def get_node_data(self, u: NodeId) -> Mapping[str, Any]:
        """
        Retrieve all attributes associated with node `u`.

        Parameters
        ----------
        u : Hashable
            Node identifier.

        Returns
        -------
        Mapping[str, Any]
            A read-only mapping of node attributes.

        Raises
        ------
        KeyError
            If the node does not exist.
        """
        return self.G.nodes[u]

    

    def set_node_data(self, u: NodeId, data: MutableMapping[str, Any], merge: bool = True) -> None:
        """
        Set or update attributes for a node.

        Parameters
        ----------
        u : Hashable
            Node identifier.
        data : MutableMapping[str, Any]
            Key–value pairs to assign as attributes.
        merge : bool, optional
            If True, update existing attributes. If False, replace
            the entire attribute mapping. Defaults to True.

        Notes
        -----
        The node is created if it does not already exist.
        """
        self.G.add_node(u)
        if merge:
            self.G.nodes[u].update(data)
        else:
            self.G.nodes[u].clear()
            self.G.nodes[u].update(data)

    

    def get_edge_data(self, u: NodeId, v: NodeId) -> Optional[Mapping[str, Any]]:
        """
        Retrieve the attribute mapping for edge (u, v).

        Parameters
        ----------
        u, v : Hashable
            Endpoints of the edge.

        Returns
        -------
        Optional[Mapping[str, Any]]
            Mapping of edge attributes, or None if the edge does not exist.

        Notes
        -----
        For multigraphs, returns attributes of the first parallel edge.
        """
        if not self.G.has_edge(u, v):
            return None

        if self._is_multi:
            ed = self.G.get_edge_data(u, v)
            if not ed:
                return None
            first_key = next(iter(ed))
            return ed[first_key]
        else:
            return self.G.get_edge_data(u, v)   

    def set_edge_data(self, u: NodeId, v: NodeId, 
                      data: MutableMapping[str, Any], 
                      merge: bool = True) -> None:
        """
        Set or update attributes for edge (u, v).

        Parameters
        ----------
        u, v : Hashable
            Endpoints of the edge.
        data : MutableMapping[str, Any]
            Key–value pairs to assign as edge attributes.
        merge : bool, optional
            If True, merge with existing attributes; if False, replace
            them entirely. Defaults to True.

        Notes
        -----
        If the edge does not exist, it will be created automatically.
        For multigraphs, attributes are applied to the first parallel edge.
        """
        self.G.add_nodes_from([u, v])

        if not self.G.has_edge(u, v):
            self.G.add_edge(u, v, **dict(data))
            return

        if self._is_multi:
            ed = self.G.get_edge_data(u, v)
            if not ed:
                self.G.add_edge(u, v, **dict(data))
                return
            first_key = next(iter(ed))
            if merge:
                ed[first_key].update(data)
            else:
                ed[first_key].clear()
                ed[first_key].update(data)
        else:
            if merge:
                self.G[u][v].update(data)
            else:
                self.G[u][v].clear()
                self.G[u][v].update(data)

    def remove_node(self, u: NodeId) -> None:
        """Remove node `u` and all incident edges.

        Parameters
        ----------
        u : Hashable
            Node identifier.

        Raises
        ------
        NetworkXError
            If the node does not exist (per NetworkX semantics).
        """
        self.G.remove_node(u)

    def remove_edge(self, u: NodeId, v: NodeId) -> None:
        """Remove edge (u, v).

        Parameters
        ----------
        u, v : Hashable
            Endpoints of the edge.

        Raises
        ------
        NetworkXError
            If the edge does not exist (per NetworkX semantics).

        Notes
        -----
        For multigraphs, all parallel edges between (u, v) are removed.
        """
        if not self._is_multi:
            self.G.remove_edge(u, v)
            return

        if self.G.has_edge(u, v):
            keys = list(self.G[u][v].keys())
            for k in keys:
                self.G.remove_edge(u, v, key=k)

    def clear(self) -> None:
        """Remove all nodes and edges from the graph.

        Notes
        -----
        After completion, the graph is empty and equivalent to a new instance.
        """
        self.G.clear()

    def bfs_shortest_path(self, source: NodeId, 
                          target: NodeId) -> Optional[Sequence[NodeId]]:
        """Compute an unweighted shortest path using breadth-first search.

        Parameters
        ----------
        source : Hashable
            Start node.
        target : Hashable
            End node.

        Returns
        -------
        Optional[Sequence[Hashable]]
            Minimal-hop path from `source` to `target`, including endpoints,
            or None if no path exists.
        """
        try:
            path = self._nx.shortest_path(self.G, source=source, 
                                          target=target, weight=None)
            return path
        except (self._nx.NetworkXNoPath, self._nx.NodeNotFound):
            return None

    def dijkstra(self, source: NodeId, target: NodeId, 
                 weight: Optional[str] = None) -> Optional[Sequence[NodeId]]:
        """Compute a weighted shortest path using Dijkstra’s algorithm.

        Parameters
        ----------
        source : Hashable
            Start node.
        target : Hashable
            End node.
        weight : str, optional
            Edge attribute name providing nonnegative weights. If None,
            all edges have weight 1.

        Returns
        -------
        Optional[Sequence[Hashable]]
            Minimum-cost path from `source` to `target`, including endpoints,
            or None if no path exists.
        """
        try:
            path = self._nx.shortest_path(self.G, source=source, 
                                          target=target, weight=weight)
            return path
        except (self._nx.NetworkXNoPath, self._nx.NodeNotFound):
            return None

    def astar(self, source: NodeId, target: NodeId, 
              heuristic: Optional[Callable[[NodeId, NodeId], float]] = None, 
              weight: Optional[str] = None) -> Optional[Sequence[NodeId]]:
        """Compute a shortest path using the A* search algorithm.

        Parameters
        ----------
        source : Hashable
            Start node.
        target : Hashable
            End node.
        heuristic : Callable[[Hashable, Hashable], float], optional
            Admissible, consistent estimate of remaining cost h(u, target).
            If None, reduces to Dijkstra’s algorithm.
        weight : str, optional
            Edge attribute name providing nonnegative weights. If None,
            all edges have weight 1.

        Returns
        -------
        Optional[Sequence[Hashable]]
            Path from `source` to `target` found by A*, including endpoints,
            or None if no path exists.
        """

        h = heuristic if heuristic is not None else (lambda u, v: 0.0)
        try:
            path = self._nx.astar_path(self.G, source, target, 
                                       heuristic=h, weight=weight)
            return path
        except (self._nx.NetworkXNoPath, self._nx.NodeNotFound):
            return None

    def degree_centrality(self) -> Mapping[NodeId, float]:
        """Compute degree centrality for all nodes.

        Returns
        -------
        Mapping[Hashable, float]
            Degree centrality scores, where
            C_D(v) and n is node count.
        """

        return self._nx.degree_centrality(self.G)

    def betweenness_centrality(self, normalized: bool = True, 
                               weight: Optional[str] = None) -> Mapping[NodeId, float]:
        """Compute betweenness centrality for all nodes.

        Parameters
        ----------
        normalized : bool, optional
            If True, normalize scores to [0, 1]. Default True.
        weight : str, optional
            Edge attribute treated as distance. If None, unweighted paths are used.

        Returns
        -------
        Mapping[Hashable, float]
            Betweenness centrality scores for each node.
        """
        return self._nx.betweenness_centrality(self.G, normalized=normalized, 
                                               weight=weight)

    def louvain(self, resolution: float = 1.0, 
                weight: Optional[str] = None):
        """Detect communities via Louvain modularity optimization.

        Parameters
        ----------
        resolution : float, optional
            Modularity resolution parameter $\\gamma$. Default 1.0.
        weight : str, optional
            Edge attribute name for weights. If None, unweighted modularity is used.

        Returns
        -------
        list[list[Hashable]]
            List of communities, each as a list of node identifiers.

        Raises
        ------
        NotImplementedError
            If neither NetworkX’s `louvain_communities` nor `python-louvain`
            is available in the environment.
        """
        # Try NetworkX’s louvain_communities if available; else fall back to python-louvain.
        try:
            from networkx.algorithms.community import louvain_communities
            comms = louvain_communities(self.G, 
                                        weight=weight, 
                                        resolution=resolution)
            return [list(c) for c in comms]
        except Exception:
            try:
                import community as community_louvain
                # Requires undirected graph
                G2 = self.G.to_undirected() if self.G.is_directed() else self.G
                tmp_weight = weight if weight is not None else "weight"
                if weight is None:
                    for u, v in G2.edges():
                        if "weight" not in G2[u][v]:
                            G2[u][v]["weight"] = 1.0
                part = community_louvain.best_partition(G2, weight=tmp_weight, 
                                                        resolution=resolution)
                groups: dict[int, list[NodeId]] = {}
                for node, cid in part.items():
                    groups.setdefault(cid, []).append(node)
                return list(groups.values())
            except Exception:
                raise NotImplementedError("Louvain unavailable: install a version of NetworkX with louvain_communities or `python-louvain`.")