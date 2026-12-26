"""Porta variantes isoladas de APP para 2.0 e 2.6, com verificação de hash e emulação."""
import csv,json,sys,zipfile,argparse,zlib
from pathlib import Path
base=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(base/'patches'),str(base/'tools')]
import firmware as fw
from versions import descriptors
from mcu import Emu,S,word,DISPATCH
sys.path.insert(0,str(base/'patches/dds'))
from tune import transmit
def test_ftw(em):
    for hz in [1,1000,100000,1000000,10000000]:
        assert abs(transmit(em,hz,False)-hz*2**31/62500000)<1.000001

def run(version,kind,output,reverse=None):
    src=base/'vendor/fnirsi'/f'2D15P_Firmware_V{version}.zip'
    original=fw.read(src)
    pos=json.loads((base/'patches/mcu/manifest.json').read_text())
    item=next(e for e in pos['changes']if e['version']==version)
    assert fw.sha(original)==item['bin_sha256']
    parts=list(descriptors(original))
    name,offset,app=next(v for v in parts if v[0].startswith('APP'))
    _,fpga_offset,fpga=next(v for v in parts if v[0].startswith('FPGA'))
    assert fw.sha(fpga)==fw.sha(fw.STOCK.read_bytes()[fw.FPGA:])
    if kind=='position':
        edits=[fw.entry(item['bin_offset'],bytes.fromhex(item['old']),bytes.fromhex(item['new']),'MCU-POS-198-EXP')]
    elif kind=='cal':
        srcspec=json.loads((base/'builds/dds-cal/manifest.json').read_text())['patches'][0]['patches'][0]
        edits=[fw.entry(0x4ce0,bytes.fromhex(srcspec['find']),bytes.fromhex(srcspec['replace']),'DDS-FTW-CAL')]
    else:
        spec=json.loads((base/'patches/trigger/manifest.json').read_text())
        edits=[fw.entry(int(r['bin_offset'],0)-16,bytes.fromhex(r['original']),bytes.fromhex(r['patched']),'TRG-05-CLAMP')for r in spec['regions']]
    buf=bytearray(original)
    for e in edits:
        i=int(e['offset'],0)
        old=bytes.fromhex(e['find'])
        assert offset<=i and i+len(old)<=offset+len(app) and original[i:i+len(old)]==old
        buf[i:i+len(old)]=bytes.fromhex(e['replace'])
    new=bytes(buf)
    assert new[fpga_offset:]==original[fpga_offset:]
    if reverse:
        assert fw.read(reverse)==new
        with output.open('xb')as f:f.write(original)
        return
    patched=new[offset:offset+len(app)]
    em=Emu(patched)
    if kind=='position':assert fw.sha(patched)==item['patched_app_sha256']
    if kind=='cal':test_ftw(em)
    if kind=='trigger':
        for path in (0,1):
            for n in range(256):
                mem={S+0x2f:word(path,1),S+0x18:word(n,1),S+0x42a:word(n,1)}
                assert em.run(DISPATCH,5,mem=mem)=='ret'
                assert em.text()==f'05 {min(247,max(n,8)):02X}'
    output.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(src)as z, zipfile.ZipFile(output/'pacote.zip','x')as dest:
        for info in z.infolist():
            value=new if info.filename.endswith('.bin')else z.read(info)
            dest.writestr(info,value)
            if info.filename.endswith('.bin'):(output/Path(info.filename).name).write_bytes(value)
    assert fw.read(output/'pacote.zip')==new
    (output/'APP.bin').write_bytes(patched)
    (output/'FPGA.bin').write_bytes(fpga)
    manifest=dict(id=kind,version=version,source_sha256=fw.sha(original),sha256=fw.sha(new),
                  crc32_original=f'{zlib.crc32(original):08X}',crc32_result=f'{zlib.crc32(new):08X}',
                  patches=edits,fpga_sha256=fw.sha(fpga),zip_sha256=fw.sha((output/'pacote.zip').read_bytes()))
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print(version,kind,fw.sha(new))
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('version',choices=['2.0.0.7','2.6.0.7'])
    parser.add_argument('kind',choices=['position','trigger','cal'])
    parser.add_argument('output',type=Path)
    parser.add_argument('--reverse',type=Path)
    run(**vars(parser.parse_args()))
