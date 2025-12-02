# collatz_rev

Reverse Collatz tree builder and exporter.

Math definition

For a node n, legal predecessors (parents) are:

- 2n (always)
- (n-1)/3 if n ≡ 4 (mod 6) — this produces an odd integer, hence valid.

Why the mod 6 rule? If n ≡ 4 (mod 6) then (n-1)/3 is integer and odd. For other
residues the expression is not a legal odd predecessor in the Collatz inverse.

Usage

Install: pip install -e . (or use pipx with the package after building)

Examples

collatz_rev --root 7 --depth 12
collatz_rev --root 1 --depth 20 --limit-nodes 20000

Outputs are written to ./out/ by default: tree.svg (or tree.dot if Graphviz not found),
tree.json (D3 hierarchy), nodes.csv and edges.csv.
