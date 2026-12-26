"""Construção local, com validação de origem, alterações de tamanho fixo e reversão."""
from pathlib import Path
import argparse, csv, hashlib, json, struct, zipfile, zlib

ROOT = Path(__file__).resolve().parents[1]
STOCK = ROOT / 'firmware/2D15P_V2.7.0.7_260826.bin'
ZIP = ROOT / 'input/2D15P_Firmware_V2.7.0.7.zip'
SHA = 'f35ff1a06f6b295d22b8982c58bb6fc8a02228ff8927e32790f21219e11433ae'
FPGA = 0x6c000
ROM = FPGA + 0xa2f1b
END = 0x125ee9

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def read(path):
    if path.suffix.lower() == '.zip':
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith('.bin')]
            require(len(names)==1, 'ZIP ambíguo')
            return archive.read(names[0])
    return path.read_bytes()

def crc(data):
    value = 0
    for byte in data:
        value ^= byte << 8
        for _ in range(8):
            value = ((value << 1) ^ (0x8005 if value & 0x8000 else 0)) & 0xffff
    return value.to_bytes(2,'big')

def records():
    for start, count, stride, length in [(0x84,1259,494,492),(0x97e11,118,1162,1156)]:
        for i in range(count):
            pos = FPGA + start + i*stride
            yield pos, pos+length

def validate(data):
    require(len(data)==END and data[:4096]==STOCK.read_bytes()[:4096], 'Cabeçalho ou tamanho incompatível')
    require(data[ROM-4:ROM]==bytes.fromhex('ed00002b'), 'ED incorreto')
    for start, end in records():
        require(crc(data[start:end])==data[end:end+2], f'CRC inválido em {start:#x}')

def entry(offset, old, new, label):
    require(len(old)==len(new)>0, 'Comprimento inválido')
    return dict(offset=hex(offset), find=old.hex(), replace=new.hex(), note=label,
                xor=bytes(a^b for a,b in zip(old,new)).hex())

def apply(data, specs, reverse=False):
    original = STOCK.read_bytes()
    require(sha(original)==SHA, 'Original local alterado')
    if reverse:
        result = apply(original,specs)
        require(data==result, 'Imagem divergente da composição esperada')
        return original
    require(sha(data)==SHA, 'Versão ou hash incompatível')
    buf = bytearray(data)
    ranges = list(records())
    used = set()
    dirty = set()
    for spec in specs:
        require(spec['source_sha256']==SHA, 'Patch incompatível')
        for patch in spec['patches']:
            pos = int(patch['offset'],0)
            old = bytes.fromhex(patch['find'])
            new = bytes.fromhex(patch['replace'])
            end = pos+len(old)
            require(len(old)==len(new)>0 and data[pos:end]==old, f'Bytes divergentes em {pos:#x}')
            require(not used.intersection(range(pos,end)), f'Colisão em {pos:#x}')
            used.update(range(pos,end))
            if not (0x1000<=pos and end<=0x6b9c0):
                region = next(((a,b) for a,b in ranges if a+4<=pos and end<=b),None)
                require(region, 'Fora de APP, CRAM ou ED')
                dirty.add(region)
            buf[pos:end] = new
    for a,b in dirty:
        buf[b:b+2] = crc(buf[a:b])
    result = bytes(buf)
    if len(specs)==1 and 'result_sha256' in specs[0]:
        require(sha(result)==specs[0]['result_sha256'],'Hash de saída divergente')
    return result

def make(identifier, changes, evidence):
    spec = dict(id=identifier, version='2.7.0.7', source_sha256=SHA, file=STOCK.name,
                evidence=evidence, dependencies=[], patches=changes)
    old = STOCK.read_bytes()
    new = apply(old,[spec])
    spec.update(result_sha256=sha(new),crc32_original=f'{zlib.crc32(old):08X}',
                crc32_result=f'{zlib.crc32(new):08X}',fpga_sha256=sha(new[FPGA:]),
                integrity=[entry(b,old[b:b+2],new[b:b+2],'CRC-16/BUYPASS') for a,b in records()
                           if old[b:b+2]!=new[b:b+2]])
    return spec

def lut(site,bank,init):
    import sys
    sys.path.insert(0,str(ROOT/'tools'))
    from fabric import book, tilemap, raw
    tile = next(t for t in tilemap() if t['loc']==site and t['kind']=='plb')
    bits = book('plb')['memory'][bank]
    require(0<=init<=65535,'INIT inválido')
    stock = STOCK.read_bytes()
    modified = {}
    for i,bit in enumerate(bits):
        frame = tile['frame']+bit//54
        col = raw(tile['bit']+bit%54)
        pos = FPGA+0x88+494*frame+col//8
        mask = 128>>(col%8)
        modified[pos] = (modified.get(pos,stock[pos]) & ~mask) | (mask if init>>i&1 else 0)
    return [entry(pos,stock[pos:pos+1],bytes([v]),f'{site}.{bank}') for pos,v in sorted(modified.items()) if v!=stock[pos]]

def build(out, data, specs):
    validate(data)
    out.mkdir(parents=True,exist_ok=False)
    (out/STOCK.name).write_bytes(data)
    (out/'FPGA.bin').write_bytes(data[FPGA:])
    (out/'APP.bin').write_bytes(data[0x1000:0x6b9c0])
    with zipfile.ZipFile(ZIP) as source, zipfile.ZipFile(out/'pacote.zip','x') as target:
        for item in source.infolist():
            target.writestr(item,data if item.filename.endswith('.bin') else source.read(item))
    require(read(out/'pacote.zip')==data,'ZIP incorreto')
    manifest = dict(patches=specs, sha256=sha(data), zip_sha256=sha((out/'pacote.zip').read_bytes()))
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False))
    print(out,sha(data))

if __name__=='__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('action',choices=['apply','reverse','extract','verify','lut','arm'])
    cli.add_argument('source',type=Path)
    cli.add_argument('out',type=Path,nargs='?')
    cli.add_argument('patch',nargs='*')
    args=cli.parse_args()
    data=read(args.source)
    if args.action=='verify':
        validate(data)
        print(sha(data))
    elif args.action in ('lut','arm'):
        require(sha(data)==SHA,'Origem incompatível')
        if args.action=='lut':
            site,bank,value=args.patch
            edits=lut(site,bank,int(value,0))
        else:
            pos,old,new=args.patch
            edits=[entry(int(pos,0),bytes.fromhex(old),bytes.fromhex(new),'Thumb')]
        require(edits,'Sem alterações')
        with args.out.open('x') as f:
            json.dump(make(args.out.stem,edits,'Edição manual, requer revisão'),f,indent=2)
    else:
        specs=[json.loads(Path(p).read_text()) for p in args.patch]
        if args.action=='extract':
            build(args.out,data,[])
        else:
            require(specs,'Informe os patches')
            reverse=args.action=='reverse'
            build(args.out,apply(data,specs,reverse),[] if reverse else specs)
