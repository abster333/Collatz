"""Reverse Collatz tree package.

Expose high-level API: predecessors, build_tree, export functions.
"""
from .core import predecessors, build_rev_tree, compute_branch_lengths
from .export import export_all

__all__ = [
    "predecessors",
    "build_rev_tree",
    "compute_branch_lengths",
    "export_all",
]
