"""Migrate the round 25 board without replacing the remaining placements or vias."""
import tempfile, pcbnew as pcb
from pathlib import Path
import build_kicad as gen
directory=gen.KDIR
path=directory/'FNIRSI_2D15P.kicad_pcb'
components=gen.load_components()
board=pcb.LoadBoard(str(path))
if board.FindFootprintByReference('U3').GetPadCount()!=144:
    raise SystemExit('Expected round 25 board. Migration already applied or footprint changed.')
with tempfile.TemporaryDirectory() as tmp:
    gen.KDIR=Path(tmp)
    new=pcb.LoadBoard(str(gen.build_kicad_pcb(components)[0]))
    for ref in 'U2 U3 U4 U5 U101 U102 U205 U206 U211 U212 J_TFT_40P'.split():
        previous=board.FindFootprintByReference(ref)
        fp=pcb.FOOTPRINT(new.FindFootprintByReference(ref))
        fp.SetPosition(previous.GetPosition())
        for pad in fp.Pads():pad.SetNetCode(0)
        board.Remove(previous)
        board.Add(fp)
    gen.KDIR=directory
for fp in board.GetFootprints():
    for pad in fp.Pads():
        if pad.GetNetname() in ['DDS_DAC_R2R_OUT','JTAG_U1','ADC_CH1_BUS16','ADC_CH2_BUS16','MCU_U2_SDRAM_BUS','FPGA_TFT_40P_RGB']:
            pad.SetNetCode(0)
tracks=[t for t in board.GetTracks() if t.GetClass()=='PCB_TRACK']
assert len(tracks)==20
for track in tracks:board.Remove(track)
out=path.with_suffix('.review.kicad_pcb')
pcb.SaveBoard(str(out),board)
check=pcb.LoadBoard(str(out))
for ref,n in dict(U3=100,U4=48,U5=48,U2=54,U101=16,U102=16,U205=16,U206=16,U211=6,U212=6,J_TFT_40P=40).items():
    fp=check.FindFootprintByReference(ref)
    assert sorted(int(p.GetNumber()) for p in fp.Pads())==list(range(1,n+1))
    assert not any(p.GetNetname() for p in fp.Pads())
    print(ref,n,fp.GetOrientationDegrees(),fp.FindPadByNumber('1').GetPosition())
assert len(check.GetFootprints())==len(board.GetFootprints())
out.replace(path)
gen.build_kicad_sch_and_net(components)
