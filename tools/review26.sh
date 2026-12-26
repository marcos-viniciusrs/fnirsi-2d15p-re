#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp)
trap 'rm -f "$tmp"' EXIT
python3 tools/acquisition26.py
python3 tools/trigger26.py
iverilog -g2012 -s trigger26_tb -o "$tmp" verilog/trigger26{,_tb}.v
vvp "$tmp"
iverilog -g2012 -s sequence26_tb -o "$tmp" verilog/trigger26.v verilog/sequence26_tb.v
vvp "$tmp"
python3 tools/package26.py
python3 tools/sync26.py
dot -Tsvg netlists/fnirsi_2d15p_v07_blocks.dot -o diagrams/2D15P_blocks_dot.svg
