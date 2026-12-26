#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
python3 tools/audit_b3.py
python3 tools/spi_truth.py
python3 tools/position.py
python3 tools/audit_spi.py
python3 tools/spi_rtl.py
iverilog -g2012 -o "$tmp/bank" verilog/spi_bank{,_tb}.v
vvp "$tmp/bank"
for tb in b3_tb fnirsi_2d15p_dds_spi_tb; do
    iverilog -g2012 -o "$tmp/$tb" verilog/fnirsi_2d15p_v07_top.v "verilog/$tb.v"
    vvp "$tmp/$tb" | tee "$tmp/log"
    if grep -q FAIL "$tmp/log"; then exit 1; fi
done
python3 tools/sync_review.py
