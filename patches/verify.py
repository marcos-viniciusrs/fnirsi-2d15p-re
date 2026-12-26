"""Auditoria da composição e comparação diferencial da APP emulada."""
import json,sys,csv
from pathlib import Path
import firmware as fw
sys.path.insert(0,str(fw.ROOT/'tools'))
from mcu import Emu,DISPATCH,OFF,APP,S,word

def trace(em,cmd,fields):
    status=em.run(DISPATCH,cmd,mem={S+k:word(v,n) for k,(v,n) in fields.items()})
    return status,em.text()
def run(selected=None):
    data=fw.read(fw.ZIP)
    assert data==fw.read(fw.STOCK)
    summary=fw.ROOT/'reports/builds.csv'
    rows=[]
    if selected and summary.exists():
        with summary.open()as f:
            rows=[r for r in list(csv.reader(f))[1:] if r[0] not in selected]
    for folder in sorted((fw.ROOT/'builds').iterdir()):
        if selected and folder.name not in selected:continue
        if not (folder/'manifest.json').exists():continue
        manifest=json.loads((folder/'manifest.json').read_text())
        specs=manifest['patches']
        result=fw.read(folder/'pacote.zip')
        assert fw.sha(result)==manifest['sha256'] and fw.sha((folder/'pacote.zip').read_bytes())==manifest['zip_sha256']
        assert result==fw.read(folder/fw.STOCK.name)==fw.apply(data,specs)
        assert fw.apply(result,specs,True)==data
        assert result[fw.FPGA:]==(folder/'FPGA.bin').read_bytes()
        assert result[OFF:OFF+len(APP)]==(folder/'APP.bin').read_bytes()
        fw.validate(result)
        changed=[i for i,(a,b)in enumerate(zip(data,result))if a!=b]
        ids=[s['id']for s in specs]
        em=Emu(result[OFF:OFF+len(APP)])
        baseline=Emu()
        diff=[]
        for cmd in range(256):
            fields={0x2f:(1,1),0x18:(0,1),0x20:(-199,4),0x454:(1000000,4)}
            before=trace(baseline,cmd,fields)
            after=trace(em,cmd,fields)
            if before!=after:diff.append(cmd)
        expected=[]
        if 'TRG-05-CLAMP-27'in ids:expected.append(5)
        if 'DDS-FTW-CAL'in ids:expected.append(16)
        if 'MCU-POS-198-EXP'in ids:expected.append(26)
        assert diff==expected,(folder,diff,expected)
        rows.append([folder.name,fw.sha(result),len(changed),sum(i<fw.FPGA for i in changed),
                      sum(i>=fw.FPGA for i in changed),' '.join(hex(i)for i in diff)])
        print(folder.name,len(changed),diff)
    with (fw.ROOT/'reports/builds.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['build','sha256','changed_bytes','mcu','fpga','changed_commands'])
        w.writerows(rows)
if __name__=='__main__':run(sys.argv[1:])
