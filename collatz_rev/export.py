"""Export utilities: Graphviz DOT/SVG, D3 JSON, CSV exports."""
from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
from typing import Dict, List

import networkx as nx


def export_dot_svg(G: nx.DiGraph, out_dir: str = "out", filename: str = "tree", order_by_doubling: bool = False) -> str:
    """Write DOT and attempt to render to SVG using `dot` binary.

    Returns path to SVG if produced, otherwise path to DOT file.
    """
    os.makedirs(out_dir, exist_ok=True)
    dot_path = os.path.join(out_dir, f"{filename}.dot")
    svg_path = os.path.join(out_dir, f"{filename}.svg")

    # Write DOT with simplified labels and highlighted odd multiples of 3
    with open(dot_path, "w", encoding="utf8") as f:
        f.write("digraph G {\n")
        # increase spacing to reduce overlap
        f.write("rankdir=LR;\n")
        f.write("graph [nodesep=0.9, ranksep=1.2];\n")
        f.write("node [shape=box, style=rounded, fontname=\"Helvetica\", fontsize=10];\n")
        for n in G.nodes:
            nd = G.nodes[n]
            # Simplified label: value and branch length only to reduce clutter
            label = f"{nd.get('value')}\\n b={nd.get('branch_len', 0)}"
            attrs = []
            attrs.append('style=filled')
            # color by type (Type I/II/III) where possible
            mod6 = nd.get('mod6')
            if mod6 == 1:
                attrs.append('fillcolor="#c6e48b"')
            elif mod6 == 3:
                attrs.append('fillcolor="#ffd59e"')
            elif mod6 == 5:
                attrs.append('fillcolor="#9ec5ff"')
            else:
                attrs.append('fillcolor=white')
            # Emphasize odd multiples of 3
            if nd.get("is_multiple_of_3") and (nd.get("value") % 2 == 1):
                attrs.append('color=firebrick')
                attrs.append('penwidth=2')
            attrs.append(f'label="{label}"')
            attr_str = ",".join(attrs)
            f.write(f'"{n}" [{attr_str}];\n')
        for u, v in G.edges:
            f.write(f'"{u}" -> "{v}";\n')
        # Optionally add invisible edges between members of the same doubling chain
        # to encourage left-to-right ordering of doubling sequences without forcing ranks.
        if order_by_doubling:
            cores = {}
            for n in G.nodes:
                val = int(G.nodes[n]["value"])
                core = val
                while core % 2 == 0:
                    core = core // 2
                cores.setdefault(core, []).append(val)
            for core, members in cores.items():
                members = sorted(members)
                # create invisible edges between consecutive members
                for a, b in zip(members, members[1:]):
                    f.write(f'"{a}" -> "{b}" [style=invis, color=gray, weight=50, constraint=true];\n')
        f.write("}\n")

    # Try to render
    dot_bin = shutil.which("dot")
    if dot_bin:
        try:
            subprocess.run([dot_bin, "-Tsvg", dot_path, "-o", svg_path], check=True)
            return svg_path
        except subprocess.CalledProcessError:
            return dot_path
    else:
        # No dot binary: return dot path and instruct user
        return dot_path


def _node_to_dict(n: int, G: nx.DiGraph, visited: set) -> Dict:
    nd = G.nodes[n]
    d = {
        "name": nd.get("value"),
        "depth": nd.get("depth"),
        "branch_len": nd.get("branch_len", 0),
        "mod6": nd.get("mod6"),
        "type": nd.get("type"),
        "has_odd_parent": nd.get("has_odd_parent"),
    }
    # children are successors
    children = [c for c in G.successors(n)]
    # To avoid loops in extremely malformed graphs, guard visited
    if not children:
        d["children"] = []
    else:
        ch = []
        for c in children:
            # pick first-parent preference handled by build of tree structure
            if c in visited:
                continue
            visited.add(c)
            ch.append(_node_to_dict(c, G, visited))
        d["children"] = ch
    return d


def export_json_tree(G: nx.DiGraph, root: int, out_dir: str = "out", filename: str = "tree") -> str:
    """Export a nested JSON suitable for D3.hierarchy. Chooses parent->child edges to build tree.

    Preference: when serializing a node with multiple parents, we prefer the 2n parent
    because it is usually the direct doubling link; however the graph G uses parent->child
    edges so successors are children already.
    """
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{filename}.json")
    # Build nested structure from root following successors edges
    visited = {root}
    data = _node_to_dict(root, G, visited)
    with open(path, "w", encoding="utf8") as f:
        json.dump(data, f, indent=2)
    return path


def export_demo_html(G: nx.DiGraph, root: int, out_dir: str = "out", filename: str = "tree") -> str:
        """Write a minimal HTML demo that loads the JSON and renders a D3 collapsible tree."""
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "demo.html")
        json_file = f"{filename}.json"
        html = """
<!doctype html>
<meta charset="utf-8">
<title>Reverse Collatz Tree Demo</title>
<style>
    body { font-family: Helvetica, Arial, sans-serif; }
    .node rect { stroke: #999; fill: #fff; }
    .node.multiples3 rect { fill: lightcoral; stroke: firebrick; }
    .link { fill: none; stroke: #555; stroke-width: 1.5px; }
</style>
<script src="https://d3js.org/d3.v7.min.js"></script>
<body>
<h3>Reverse Collatz Tree (root: __ROOT__)</h3>
<div id="chart"></div>
<script>
fetch('__JSONFILE__').then(r=>r.json()).then(data=>{
    const width = 1200, height = 800;
    const root = d3.hierarchy(data);
    const tree = d3.tree().nodeSize([20, 120]);
    tree(root);
    const svg = d3.select('#chart').append('svg')
        .attr('width', width).attr('height', height)
        .append('g').attr('transform','translate(40,40)');

    // links
    svg.selectAll('.link')
        .data(root.links())
        .enter().append('path')
            .attr('class','link')
            .attr('d', d3.linkHorizontal().x(d=>d.y).y(d=>d.x));

    // nodes
    const node = svg.selectAll('.node')
        .data(root.descendants())
        .enter().append('g')
            .attr('class', d=> 'node' + (d.data.has_odd_parent ? '' : '') + (d.data.mod6===3 && (d.data.name%2===1) ? ' multiples3' : ''))
            .attr('transform', d=>`translate(${d.x},${d.y})`);

    node.append('rect')
        .attr('x', -30).attr('y', -10).attr('width', 60).attr('height', 20)
        .attr('rx',4).attr('ry',4).style('fill', d=> (d.data.mod6===3 && (d.data.name%2===1)) ? 'lightcoral' : '#fff')
        .style('stroke', d=> (d.data.mod6===3 && (d.data.name%2===1)) ? 'firebrick' : '#999');

    node.append('text')
        .attr('dy', 4)
        .attr('text-anchor','middle')
        .text(d => `${d.data.name} b=${d.data.branch_len}`)
        .style('font-size','10px');
}).catch(e=>{document.getElementById('chart').innerText='Failed to load JSON: '+e});
</script>
</body>
"""
        # replace placeholders
        html = html.replace('__ROOT__', str(root)).replace('__JSONFILE__', json_file)
        # enhance demo with collapse/expand, zoom/pan, spacing by subtree size, and color by type
        interactive = '''
<script>
fetch('__JSONFILE__').then(r=>r.json()).then(data=>{
    const width = 1200, height = 900;
    // compute subtree sizes
    function size(node){
        if(!node.children || node.children.length===0) return 1;
        let s = 0; for(const c of node.children) s += size(c); node._subtree = s; return s;
    }
    size(data);

    const root = d3.hierarchy(data, d=>d.children);
    // layout with node separation proportional to subtree size
    const tree = d3.tree().nodeSize([20, 1]);
    // apply a custom separation when computing positions
    tree.separation((a,b)=> (a.parent==b.parent?1:(a._subtree> b._subtree?1.5:1)) );
    tree(root);

    // scale x positions by subtree cumulative width
    let maxY = 0; root.each(n=> maxY = Math.max(maxY, n.y));
    const svg = d3.select('#chart').append('svg')
        .attr('width', width).attr('height', height)
        .call(d3.zoom().on('zoom', (e)=>{g.attr('transform', e.transform);}));
    const g = svg.append('g').attr('transform','translate(40,40)');

    // links
    const link = g.selectAll('.link')
        .data(root.links()).enter().append('path')
            .attr('class','link')
            .attr('d', d3.linkHorizontal().x(d=>d.y*6).y(d=>d.x));

    // nodes
    const node = g.selectAll('.node')
        .data(root.descendants()).enter().append('g')
            .attr('class', d=> 'node ' + (d.data.mod6===3 && (d.data.name%2===1) ? 'multiples3' : '') )
            .attr('transform', d=>`translate(${d.x},${d.y*6})`)
            .on('click', (e,d)=>{
                 if(d.children){ d._children = d.children; d.children = null; } else { d.children = d._children; d._children = null; }
                 update();
            });

    node.append('rect')
        .attr('x', -30).attr('y', -10).attr('width', 60).attr('height', 20).attr('rx',4).attr('ry',4)
        .style('fill', d=> color_by_type(d.data.mod6))
        .style('stroke', '#333');

    node.append('text')
        .attr('dy',4).attr('text-anchor','middle')
        .text(d=> `${d.data.name} b=${d.data.branch_len}`)
        .style('font-size','10px');

    function color_by_type(mod6){
        if(mod6===1) return '#c6e48b'; // Type I
        if(mod6===3) return '#ffd59e'; // Type II
        if(mod6===5) return '#9ec5ff'; // Type III
        return '#fff';
    }

    function update(){
        // recompute layout
        tree(root);
        g.selectAll('.node')
            .data(root.descendants())
            .transition().duration(300)
            .attr('transform', d=>`translate(${d.x},${d.y*6})`);
        g.selectAll('.link')
            .data(root.links())
            .transition().duration(300)
            .attr('d', d3.linkHorizontal().x(d=>d.y*6).y(d=>d.x));
    }

}).catch(e=>{document.getElementById('chart').innerText='Failed to load JSON: '+e});
</script>
'''
        html = html.replace('</script>\n</body>', interactive + '\n</body>')
        with open(path, 'w', encoding='utf8') as f:
                f.write(html)
        return path


def export_csv(G: nx.DiGraph, out_dir: str = "out") -> Dict[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    nodes_path = os.path.join(out_dir, "nodes.csv")
    edges_path = os.path.join(out_dir, "edges.csv")

    with open(nodes_path, "w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "value",
            "depth",
            "branch_len",
            "mod6",
            "type",
            "has_odd_parent",
            "is_multiple_of_3",
        ])
        for n in G.nodes:
            nd = G.nodes[n]
            writer.writerow([
                nd.get("value"),
                nd.get("depth"),
                nd.get("branch_len", 0),
                nd.get("mod6"),
                nd.get("type"),
                nd.get("has_odd_parent"),
                nd.get("is_multiple_of_3"),
            ])

    with open(edges_path, "w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(["parent", "child"])
        for u, v in G.edges:
            writer.writerow([u, v])

    return {"nodes": nodes_path, "edges": edges_path}


def export_all(G: nx.DiGraph, root: int, out_dir: str = "out", order_by_doubling: bool = False) -> Dict[str, str]:
    svg = export_dot_svg(G, out_dir=out_dir, order_by_doubling=order_by_doubling)
    jsonp = export_json_tree(G, root, out_dir=out_dir)
    demo = export_demo_html(G, root, out_dir=out_dir)
    csvs = export_csv(G, out_dir=out_dir)
    return {"svg_or_dot": svg, "json": jsonp, "demo": demo, **csvs}
