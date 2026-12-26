"""Editor ED 002B. CSV decimal ou HEX, amostras MSB-first de 9 bits."""
import argparse, csv, json, math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import firmware as fw

def unpack(data):
    bits=int.from_bytes(data[fw.ROM:fw.ROM+1152],'big')
    return [(bits>>(9*(1023-i)))&511 for i in range(1024)]

def pack(samples):
    fw.require(len(samples)==1024,'São necessárias 1024 amostras')
    bits=0
    for value in samples:
        fw.require(0<=value<=255,'Amplitude fora de 0–255')
        bits=(bits<<9)|value
    return bits.to_bytes(1152,'big')

def waveform(kind,tones,phase,offset,peak):
    samples=[]
    for i in range(1024):
        t=(i/1024+phase/360)%1
        if kind=='triangle':
            v=1-4*abs(t-.5)
        elif kind=='chirp':
            v=math.sin(math.tau*(t+7*t*t))
        else:
            v=sum(a*math.sin(math.tau*n*t) for n,a in tones)/sum(abs(a) for n,a in tones)
        samples.append(round(offset+peak*v))
    return samples

def import_table(path):
    if path.suffix.lower()=='.hex':
        return [int(line,16) for line in path.read_text().splitlines()]
    with path.open() as f:
        rows=list(csv.DictReader(f))
    fw.require([int(row['indice']) for row in rows]==list(range(1024)),'Índices inválidos')
    return [int(row['amplitude']) for row in rows]

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('mode',choices=['extract','triangle','tones','chirp','import'])
    cli.add_argument('output',type=Path)
    cli.add_argument('--source',type=Path,default=fw.STOCK)
    cli.add_argument('--table',type=Path)
    cli.add_argument('--tone',action='append',default=[],help='harmônica:amplitude')
    cli.add_argument('--phase',type=float,default=0)
    cli.add_argument('--offset',type=int,default=127)
    cli.add_argument('--peak',type=int,default=127)
    a=cli.parse_args()
    data=fw.read(a.source)
    fw.require(data[fw.ROM-4:fw.ROM]==bytes.fromhex('ed00002b'),'ED ausente')
    original=unpack(data)
    if a.mode=='extract':
        fw.validate(data)
        with a.output.open('x') as f:
            w=csv.writer(f)
            w.writerow(['indice','amplitude'])
            w.writerows(enumerate(original))
        return
    fw.require(fw.sha(data)==fw.SHA,'Use a versão original 2.7.0.7')
    if a.mode=='import':
        values=import_table(a.table)
    else:
        tones=[(int(n),float(v)) for n,v in (s.split(':') for s in a.tone or ['1:1','3:0.5'])]
        fw.require(all(1<=n<=511 and math.isfinite(v) for n,v in tones) and any(v for n,v in tones),'Harmônicas inválidas')
        fw.require(a.peak>=0,'Amplitude inválida')
        values=waveform(a.mode,tones,a.phase,a.offset,a.peak)
    payload=pack(values)
    change=fw.entry(fw.ROM,pack(original),payload,'ED002B x8y27.EMB3')
    spec=fw.make('DDS-'+a.mode,[change],'reconstruction/v07/sine_ports.csv, tools/sim_validate.py')
    spec['parameters']={k:str(v) for k,v in vars(a).items()}
    spec['lut_changes']=[]
    fw.build(a.output,fw.apply(data,[spec]),[spec])
    (a.output/'patch.json').write_text(json.dumps(spec,indent=2))
    (a.output/'wave.hex').write_text(''.join(f'{v:03x}\n' for v in values))
    print('Amostras alteradas',sum(x!=y for x,y in zip(values,original)))
if __name__=='__main__':
    main()
