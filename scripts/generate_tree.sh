#!/usr/bin/env bash
set -euo pipefail

# Usage: ./scripts/generate_tree.sh [root] [depth] [limit_nodes] [outdir]
# Example: ./scripts/generate_tree.sh 7 12 50000 out

ROOT=${1:-7}
DEPTH=${2:-12}
LIMIT=${3:-50000}
OUTDIR=${4:-out}

# prefer project venv python if present
if [ -x "./.venv/bin/python" ]; then
  PY="./.venv/bin/python"
else
  if command -v python3 >/dev/null 2>&1; then
    PY=$(command -v python3)
  else
    PY=$(command -v python)
  fi
fi

echo "Using python: $PY"
echo "Building reverse Collatz tree root=$ROOT depth=$DEPTH limit=$LIMIT -> $OUTDIR"

"$PY" -m collatz_rev.cli --root "$ROOT" --depth "$DEPTH" --limit-nodes "$LIMIT" --out "$OUTDIR"

DOT="$OUTDIR/tree.dot"
SVG="$OUTDIR/tree.svg"

if command -v dot >/dev/null 2>&1; then
  if [ -f "$DOT" ]; then
    echo "Rendering $DOT -> $SVG"
    dot -Tsvg "$DOT" -o "$SVG"
    echo "Wrote $SVG"
  else
    echo "$DOT not found; CLI may have already written an SVG"
  fi
else
  echo "Graphviz 'dot' not found. DOT written to $DOT. Install graphviz to render SVG (brew install graphviz)."
fi

echo "Outputs:"
ls -la "$OUTDIR" || true
