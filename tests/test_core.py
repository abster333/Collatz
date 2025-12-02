import pytest

from collatz_rev.core import predecessors, build_rev_tree, compute_branch_lengths


def test_predecessors_examples():
    assert set(predecessors(28)) == {56, 9}
    # 22 % 6 == 4 so (22-1)//3 == 7 is a valid odd predecessor
    assert set(predecessors(22)) == {44, 7}
    assert set(predecessors(16)) == {32, 5}
    # 10 % 6 == 4 so (10-1)//3 == 3 is also a valid odd predecessor
    assert set(predecessors(10)) == {20, 3}


def test_bfs_depth_and_branch_len_small():
    G = build_rev_tree(7, depth=3, limit_nodes=1000)
    # depth attributes
    depths = {n: G.nodes[n]["depth"] for n in G.nodes}
    assert depths[7] == 0
    # compute branch lengths
    bl = compute_branch_lengths(G)
    # root branch_len should be >=0 and present
    assert G.nodes[7]["branch_len"] == bl[7]
    # leaves have branch_len 0
    leaves = [n for n in G.nodes if G.out_degree(n) == 0]
    assert all(G.nodes[n]["branch_len"] == 0 for n in leaves)


def test_stop_at_odd_multiple_of_3():
    # Build a small tree where 9 would appear as a predecessor; Ensure it's a leaf
    G = build_rev_tree(3, depth=5)
    # If 9 is present, it should not have parents expanded (out_degree == 0)
    if 9 in G.nodes:
        assert G.out_degree(9) == 0
