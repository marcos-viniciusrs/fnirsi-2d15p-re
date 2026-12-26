#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
dir=kicad/2D15P_R29/2D15P_R29
out=pcb_analysis/registro29
if [[ ${1-} == --photos ]]; then
 python3 tools/register29.py >logs/29-registration.log
 python3 tools/routes29.py >logs/29-routes.log
fi
python3 tools/kicad29.py >logs/29-board.log
kicad-cli pcb drc --schematic-parity -o logs/29-parity.drc "$dir.kicad_pcb"
kicad-cli sch erc -o logs/29.erc "$dir.kicad_sch"
kicad-cli sch export pdf -o "$out/mapa.pdf" "$dir.kicad_sch"
kicad-cli pcb render --width 1800 --height 1060 --zoom 1.45 --background opaque -o "$out/kicad.png" "$dir.kicad_pcb" >logs/29-render.log 2>&1
python3 tools/verify29.py >logs/29-verify.log
python3 tools/view29.py
