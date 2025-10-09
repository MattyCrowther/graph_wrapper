from __future__ import annotations
from typing import (
    Any,
    Iterable,
    Optional,
    Protocol,
    Mapping,
    MutableMapping,
    Tuple,
    Hashable,
    Sequence, 
    Callable
)

NodeId = Hashable
Edge = Tuple[NodeId, NodeId]
EdgeAttr = Tuple[NodeId, NodeId, Mapping[str, Any]]


class Adapter(Protocol):
    """Defines the common interface all graph backends must satisfy.
    """

    def add_nodes(self, nodes: Iterable[NodeId]) -> None: 
        """Add a collection of nodes to the graph.

        Each element of `nodes` must be a valid node identifier.
        Implementations must ensure idempotent addition—existing nodes are not duplicated.
        Any required internal structures for new nodes must be initialized.
        """
        ...

    def add_edges(self, edges: Iterable[Edge] | Iterable[EdgeAttr]) -> None: 
        """Add a collection of edges to the graph.

        Each element of `edges` may be a 2-tuple (u, v) or a 3-tuple (u, v, attr_dict).
        Backends must automatically add missing endpoint nodes.
        If multiple edges between the same endpoints are not supported,
        the most recent attributes must overwrite prior ones.
        """
        ...

    
    def nodes(self) -> Iterable[NodeId]: 
        """Return an iterable of all node identifiers in the graph.

        The order of iteration is backend-defined but must be deterministic
        for a fixed graph state.
        """
        ...

    def edges(self) -> Iterable[EdgeAttr]: 
        """Return an iterable of all edges as 3-tuples (u, v, attr_dict).

        Each attr_dict must be a mapping, even if empty.
        If the graph is undirected, each edge must appear only once.
        """
        ...


    
    def neighbors(self, u: NodeId) -> Iterable[NodeId]:
        """Return an iterable of node identifiers adjacent to node `u`.

        For directed graphs, this must yield successors of `u`.
        If `u` does not exist, an empty iterable may be returned or an error raised
        consistent with the backend’s convention.
        """ 
        ...

    def has_edge(self, u: NodeId, v: NodeId) -> bool: 
        """Return True if an edge exists between nodes `u` and `v`.

        For directed graphs, this checks the edge direction (u → v).
        """
        ...

    def number_of_nodes(self) -> int: 
        """Return the total number of nodes currently in the graph."""
        ...

    def number_of_edges(self) -> int: 
        """Return the total number of edges currently in the graph.
        For undirected graphs, each undirected edge is counted once.
        For multigraphs, parallel edges must each contribute one to the count.
        """
        ...

    def degree(self, u: NodeId) -> int: 
        """Return the degree of node `u`.

        In undirected graphs, this equals the number of incident edges.
        In directed graphs, this must return the sum of in- and out-degree.
        """
        ...

    def is_directed(self) -> bool: 
        """Return True if the graph is directed, otherwise False."""
        ...

    
    def get_node_data(self, u: NodeId) -> Mapping[str, Any]: 
        """Return a mapping of all attributes associated with node `u`.

        If no attributes exist, an empty mapping must be returned.
        If the node does not exist, behavior is backend-defined.
        """
        ...

    def set_node_data(self, u: NodeId, data: MutableMapping[str, Any], 
                      merge: bool = True) -> None: 
        """Set or update attributes for node `u`.

        If `merge=True`, update the existing attribute mapping.
        If `merge=False`, replace it entirely with a shallow copy of `data`.
        Nodes not already present must be created automatically.
        """
        ...

    def get_edge_data(self, u: NodeId, 
                      v: NodeId) -> Optional[Mapping[str, Any]]: 
        """Return the attribute mapping for edge (u, v).

        If the edge does not exist, return None.
        Returned mappings must reflect the current attribute state of the edge.
        """
        ...

    def set_edge_data(self,u: NodeId,v: NodeId,
                      data: MutableMapping[str, Any],
                      merge: bool = True) -> None: 
        """Set or update attributes for edge (u, v).

        If `merge=True`, update existing edge attributes.
        If `merge=False`, replace the mapping entirely.
        If the edge does not exist, it must be created automatically.
        """
        ...

    
    def remove_node(self, u: NodeId) -> None: 
        """Remove node `u` and all incident edges from the graph.

        If the node does not exist, the method must either raise a backend-consistent
        exception or perform no operation.
        """
        ...

    def remove_edge(self, u: NodeId, v: NodeId) -> None: 
        """Remove the edge (u, v) from the graph.
        If the edge does not exist, the method must either raise a backend-consistent
        exception or perform no operation.
        For multigraphs, all parallel edges between (u, v) must be removed.
        """
        ...

    def clear(self) -> None: 
        """Remove all nodes and edges, resetting the graph to an empty state.

        After this operation, the graph must behave as if newly initialized.
        """
        ...

    def bfs_shortest_path(self, source: NodeId, 
                          target: NodeId) -> Optional[Sequence[NodeId]]:
        """Compute the shortest path between `source` and `target` using breadth-first search.

        This algorithm treats all edges as unweighted.
        If no path exists, the method must return None.
        The returned sequence must include both endpoints and represent
        the minimal-hop path.
        """
        ...

    def dijkstra(self, source: NodeId, 
                 target: NodeId, 
                 weight: Optional[str] = None) -> Optional[Sequence[NodeId]]:
        """Compute the shortest path between `source` and `target` using Dijkstra’s algorithm.

        Edge weights are taken from the attribute named by `weight`.
        If `weight` is None, all edges are assumed to have weight 1.
        If no path exists, return None.
        The returned sequence must include both endpoints and represent
        the minimum total weight path.
        """
        ...

    def astar(self, source: NodeId, 
              target: NodeId, 
              heuristic: Optional[Callable[[NodeId, NodeId], float]] = None, 
              weight: Optional[str] = None) -> Optional[Sequence[NodeId]]:
        """Compute the shortest path between `source` and `target` using the A* search algorithm.

        The `heuristic(u, v)` function must return an admissible nonnegative estimate
        of the cost from node `u` to `v`.
        If `heuristic` is None, the function must behave as Dijkstra’s algorithm.
        If `weight` is provided, it specifies the edge attribute used as cost.
        If no path exists, return None.
        """
        ...

    def degree_centrality(self) -> Mapping[NodeId, float]:
        """Compute the degree centrality for each node.

        Degree centrality is defined as:

            C_D(v) = degree(v) / (n - 1)

        where n is the total number of nodes.
        The method must return a mapping from node identifiers to centrality scores.
        """
        ...

    def betweenness_centrality(self, normalized: bool = True, 
                               weight: Optional[str] = None) -> Mapping[NodeId, float]:
        """Compute betweenness centrality for all nodes.

        If `normalized` is True, values must be normalized to the range [0, 1].
        If `weight` is provided, edge weights must be treated as distances.
        The method must return a mapping from node identifiers to betweenness scores.
        """
        ...

    def louvain(self, resolution: float = 1.0, 
                weight: Optional[str] = None):
        """Detect communities using the Louvain modularity optimization algorithm.

        The method must return a list of communities, each represented
        as a list of node identifiers.
        `resolution` controls the modularity scale parameter.
        If the backend does not support this algorithm, NotImplementedError must be raised.
        """
        ...
