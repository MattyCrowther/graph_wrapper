# graph_wrapper
A generic wrapper for an in-memory graph.  
You code against a stable `Graph` API. Backends plug in via an `Adapter` protocol.

---

## Install
```bash
pip install networkx rustworkx
```
## Example Usage
```python
from graph import Graph, Node, Edge  # your user-facing wrapper

g = Graph(backend="networkx")  # or backend="rustworkx"

g.add_nodes(["A", "B", "C"])
g.add_edges([("A", "B"), Edge("B", "C", {"w": 2})])

assert g.number_of_nodes() == 3
assert g.has_edge("A", "B") is True
```

### Attributes
```python
g.set_node_data("A", {"color": "red"})
print(dict(g.get_node_data("A")))   # {'color': 'red'}

g.set_edge_data("A", "B", {"cap": 5})
print(dict(g.get_edge_data("A", "B")))  # {'cap': 5}
```

### Paths and centrality
```python
# Unweighted shortest path
print(g.paths.bfs_shortest_path("A", "C"))  # e.g. ['A', 'B', 'C']

# Dijkstra with weights
print(g.paths.dijkstra("A", "C", weight="w"))

# Degree centrality
print(g.centrality.degree())  # {'A': 0.5, 'B': 1.0, 'C': 0.5}
```
Algorithms route to the backend if available. If a backend does not implement a method, NotImplementedError is raised.

### Selecting a backend
```python
# By name
g = Graph(backend="networkx")
g = Graph(backend="rustworkx")

# Or inject an adapter instance directly
from interfaces.networkx_adapter import NXAdapter
from interfaces.rustworkx_adapter import RXAdapter

g_nx = Graph(adapter=NXAdapter(directed=False))
g_rx = Graph(adapter=RXAdapter(directed=True))
```
## Implemented adapters
Each adapter provides a thin translation layer between the unified `Graph` interface and a specific backend library (e.g. NetworkX, rustworkx).  
They expose the same structural contract — node and edge operations, attribute management, and algorithm access — so that user code remains backend-agnostic.

Internally:
- **Node and Edge Mapping** – Adapters maintain a consistent mapping between user-specified node IDs and backend-specific indices or handles.  
- **Attribute Synchronization** – All adapters store and retrieve node/edge attributes as standard Python dictionaries for portability.  
- **Algorithm Delegation** – Pathfinding and centrality calls are passed directly to the backend’s optimized implementations when available.  
- **Fallback and Consistency** – Missing methods or unsupported features (e.g. multigraphs in rustworkx) raise `NotImplementedError`, ensuring predictable behavior.

This design lets you switch between adapters (e.g. `networkx` ↔ `rustworkx`) with no code changes other than initialization.

| Adapter | Module | Dependency | Directed | Multigraph | Shortest Path | A* | Centrality | Louvain |
|----------|---------|-------------|-----------|-------------|----------------|----|-------------|----------|
| NetworkX (`NXAdapter`) | `interfaces/networkx_adapter.py` | `networkx` | Yes | Yes | Yes | Yes | Yes | Yes |
| rustworkx (`RXAdapter`) | `interfaces/rustworkx_adapter.py` | `rustworkx` | Yes | No | Yes | Yes | Yes | Partial |
| Simple (test) | `tests/_simple_adapter.py` | none | Yes | No | No | No | No | No |

