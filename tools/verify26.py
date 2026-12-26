"""Validate the annotated frame and current KiCad board against the derived files."""
import csv,base64,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew
root=Path(__file__).resolve().parents[1]
folder=root/'pcb_analysis/guia26'
svg=ET.parse(folder/'placa.svg')
photo=svg.getroot()[0].get('{http://www.w3.org/1999/xlink}href').split(',')[1]
assert base64.b64decode(photo)==(root/'repositories/frames/frame_00569.png').read_bytes()
html=(folder/'guia.html').read_text()
assert photo in html
script=html.split('<script>')[1].split('</script>')[0]
subprocess.run(['node','--check'],input=script.encode(),check=True)
with (folder/'pontos.csv').open() as f:points=list(csv.DictReader(f))
assert len(points)==len(set(r['id'] for r in points))==390
assert all(0<float(p['x_px'])<3044 and 0<float(p['y_px'])<1616 for p in points)
assert len([p for p in points if p['grupo']=='MCU'])==100
print('PNG identical in SVG and HTML. 390 unique points. JS syntax OK.')
board=pcbnew.LoadBoard(str(root/'kicad/FNIRSI_2D15P/FNIRSI_2D15P.kicad_pcb'))
for ref,n in dict(U2=54,U3=100,U4=48,U5=48,U101=16,U102=16,U205=16,U206=16,U211=6,U212=6,J_TFT_40P=40).items():
    fp=board.FindFootprintByReference(ref)
    assert sorted(int(p.GetNumber()) for p in fp.Pads())==list(range(1,n+1))
    assert not any(p.GetNetname() for p in fp.Pads())
    print(ref,n,'no guessed nets')
print(len(board.GetFootprints()),'footprints',len(board.GetTracks()),'track/via objects')
assert not any(x.GetClass()=='PCB_TRACK' for x in board.GetTracks())
ET.parse(root/'netlists/fnirsi_2d15p_v07_blocks.graphml')
ET.parse(root/'diagrams/2D15P_arquitetura_hierarquica.svg')
