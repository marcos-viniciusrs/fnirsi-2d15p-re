"""Verifica a imagem reconstruída sobre a lógica recuperada e os 1024 endereços."""
from editor import fw,unpack,pack,waveform
import json,sys,math,cmath
sys.path.insert(0,str(fw.ROOT/'tools'))
from sim_validate import simulate_v07_spi_and_dds
out=fw.ROOT/'builds/dds-13'
orig=fw.read(fw.ZIP)
spec=json.loads((out/'patch.json').read_text())
data=fw.read(out/'pacote.zip')
assert fw.apply(data,[spec],True)==orig
assert data[:fw.ROM]==orig[:fw.ROM] and data[fw.ROM+1154:]==orig[fw.ROM+1154:]
assert pack(unpack(orig))==orig[fw.ROM:fw.ROM+1152]
assert unpack(orig)==[int(a,16) for a in (fw.ROOT/'verilog/sine.hex').read_text().splitlines()]
assert unpack(data)==waveform('tones',[(1,1),(3,.5)],0,127,127)
rom=unpack(data)
sim=simulate_v07_spi_and_dds(rom,1026,1<<21)
assert sim['phase_accum_68_cycles_exact_match'] and sim['spi_test_1kHz_match'] and sim['spi_test_amp_match']
trace=sim['trace'][1:1025]
assert [s['rom_addr'] for s in trace]==list(range(1024))
assert [s['sine'] for s in trace]==rom
assert [s['dac'] for s in trace]==[(v*255)>>8 for v in rom]
amps=[abs(sum(v*cmath.exp(-math.tau*1j*k*i/1024) for i,v in enumerate(rom)))/512 for k in range(1,6)]
print('ROM, SPI, fase, 1024 endereços, produto e reversão OK. Harmônicas',amps)
assert abs(amps[2]/amps[0]-.5)<.002
(out/'simulation.json').write_text(json.dumps(dict(samples=trace,amplitudes=amps)))
for mode in ['triangle','chirp']:
    vals=waveform(mode,[],0,127,127)
    assert len(pack(vals))==1152
for bad in ([0]*1023,[256]*1024):
    try:pack(bad)
    except ValueError:continue
    raise AssertionError('Entrada inválida aceita')
for source,patches in [(orig,[spec,spec]),(data,[spec])]:
    try:fw.apply(source,patches)
    except ValueError:continue
    raise AssertionError('Colisão ou origem inválida aceita')
print('Validação de entradas e rejeição de colisões OK')
