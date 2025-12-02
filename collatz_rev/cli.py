"""Command-line interface for collatz_rev."""
from __future__ import annotations

import argparse
import sys

from .core import build_rev_tree, compute_branch_lengths
from .export import export_all


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build reverse Collatz tree and export visualizations")
    parser.add_argument("--root", type=int, required=True, help="odd root value")
    parser.add_argument("--depth", type=int, required=True, help="max BFS depth (non-negative)")
    parser.add_argument("--limit-nodes", type=int, default=50000, help="hard cap on nodes")
    parser.add_argument("--out", type=str, default="out", help="output directory")
    parser.add_argument("--no-stop-mult3", action="store_true", help="do not stop expanding at odd multiples of 3")
    parser.add_argument("--doubling-order", action="store_true", help="encourage left-right ordering of doubling chains using invisible edges in DOT")
    args = parser.parse_args(argv)

    root = args.root
    depth = args.depth
    cap = args.limit_nodes
    out = args.out

    # validation
    if root <= 0 or root % 2 == 0:
        print("--root must be a positive odd integer", file=sys.stderr)
        return 2
    if depth < 0:
        print("--depth must be non-negative", file=sys.stderr)
        return 2

    stop_at_odd_mult3 = not args.no_stop_mult3
    G = build_rev_tree(root, depth, limit_nodes=cap, stop_at_odd_mult3=stop_at_odd_mult3)
    compute_branch_lengths(G)
    res = export_all(G, root, out_dir=out, order_by_doubling=args.doubling_order)
    print("Exported:")
    for k, v in res.items():
        print(f"  {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
