"""Core algorithms for reverse Collatz tree construction and metrics.

The reverse predecessors of n are:
- 2*n (always)
- (n-1)/3 if n % 6 == 4 (this produces an odd parent)

We build a directed graph with edges parent -> child to make layouts natural.
"""
from __future__ import annotations

from collections import deque
from typing import Dict, Iterable, List, Set, Tuple

import networkx as nx


def predecessors(n: int) -> List[int]:
    """Return the legal predecessors (parents) of n in the Collatz graph.

    Args:
        n: positive integer node value

    Returns:
        list of parent integers (2*n always, and (n-1)//3 when n % 6 == 4)
    """
    if n <= 0:
        raise ValueError("n must be positive")
    parents = [2 * n]
    if n % 6 == 4:
        p = (n - 1) // 3
        # When n % 6 == 4, (n-1)/3 is guaranteed odd; still ensure integer
        if p >= 1 and p % 2 == 1:
            parents.append(p)
    return parents


def build_rev_tree(root: int, depth: int, limit_nodes: int = 50000, stop_at_odd_mult3: bool = True) -> nx.DiGraph:
    """Build a reverse Collatz tree up to a given depth using BFS.

    Stops expanding a node if it is an odd multiple of 3 (e.g. 9). In that case
    the node is added to the graph but its predecessors are not expanded. This
    truncation prevents exploring chains past known stopping points.

    Args:
        root: positive odd integer root value (depth 0)
        depth: non-negative int maximum BFS depth (levels from root)
        limit_nodes: maximum nodes to include (hard cap)

    Returns:
        NetworkX DiGraph with edges parent -> child. Node attribute 'value' set.
    """
    if root <= 0 or root % 2 == 0:
        raise ValueError("root must be a positive odd integer")
    if depth < 0:
        raise ValueError("depth must be non-negative")
    G = nx.DiGraph()
    G.add_node(root, value=root, depth=0)

    seen: Set[int] = {root}
    q = deque([root])
    current_depth = 0
    # Track depth levels explicitly
    levels = {0: [root]}

    for d in range(1, depth + 1):
        levels[d] = []
        # Process previous level
        for v in levels[d - 1]:
            # Optionally stop expansion for odd multiples of 3
            if stop_at_odd_mult3 and (v % 2 == 1) and (v % 3 == 0):
                # do not expand predecessors of this node
                continue
            for p in predecessors(v):
                if p not in seen:
                    if len(seen) >= limit_nodes:
                        return G
                    seen.add(p)
                    G.add_node(p, value=p, depth=d)
                    levels[d].append(p)
                # always add edge from parent->child even if parent was seen earlier
                G.add_edge(p, v)
        # stop early if no new nodes
        if not levels[d]:
            break

    # Add derived attributes: mod6, type, has_odd_parent, is_multiple_of_3
    for n in list(G.nodes):
        val = G.nodes[n]["value"]
        G.nodes[n]["mod6"] = val % 6
        G.nodes[n]["type"] = _type_from_mod6(val % 6)
        # has odd parent: whether an odd parent exists among predecessors in G
        parents = list(G.predecessors(n))
        G.nodes[n]["has_odd_parent"] = any((p % 2 == 1) for p in parents)
        G.nodes[n]["is_multiple_of_3"] = (val % 3 == 0)

    return G


def _type_from_mod6(m: int) -> str:
    if m == 1:
        return "Type I"
    if m == 3:
        return "Type II"
    if m == 5:
        return "Type III"
    return "Other"


def compute_branch_lengths(G: nx.DiGraph) -> Dict[int, int]:
    """Compute branch_len for each node: longest path downward (towards leaves).

    Leaves have branch_len 0. For others, 1 + max(branch_len[child]).

    Returns dict node->branch_len and sets attribute on nodes.
    """
    if not nx.is_directed_acyclic_graph(G):
        # The constructed reverse tree should be DAG, but guard anyway
        # We'll compute with topological order; cycles would break this.
        # If cycles exist, raise.
        raise ValueError("Graph must be a DAG to compute branch lengths")

    branch_len: Dict[int, int] = {}
    # process in reverse topological order so children first
    for n in reversed(list(nx.topological_sort(G))):
        children = list(G.successors(n))
        if not children:
            branch_len[n] = 0
        else:
            branch_len[n] = 1 + max(branch_len[c] for c in children)

    for n, bl in branch_len.items():
        G.nodes[n]["branch_len"] = bl

    return branch_len
