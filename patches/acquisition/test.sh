#!/bin/bash
set -eu
dir=patches/acquisition
iverilog -g2012 -o "$dir/test.vvp" "$dir/peak.v" "$dir/peak_tb.v"
vvp "$dir/test.vvp"
.venv/bin/yowasp-yosys -Q -p "read_verilog $dir/peak.v; synth_anlogic -top peak4; stat; write_json $dir/peak4.json" >logs/34-peak-synth.log 2>&1
tail -25 logs/34-peak-synth.log
