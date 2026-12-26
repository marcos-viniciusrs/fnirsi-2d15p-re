"""Importa patches dos módulos e monta variantes isoladas e combinadas."""
import firmware as fw
import json
from pathlib import Path
root=Path(__file__).resolve().parent
data=fw.read(fw.STOCK)
def load(path):
    return json.loads(path.read_text())
def assemble():
    tr=load(root/'trigger/manifest.json')
    pos=load(root/'mcu/manifest.json')
    p=next(i for i in pos['changes'] if i['version']=='2.7.0.7')
    trigger=fw.make(tr['id'],[fw.entry(int(r['bin_offset'],0),bytes.fromhex(r['original']),
                         bytes.fromhex(r['patched']),'Limite 0x05')for r in tr['regions']],tr['evidence'])
    assert tr['result_sha256']==trigger['result_sha256']
    position=fw.make(pos['id'],[fw.entry(p['bin_offset'],bytes.fromhex(p['old']),
                     bytes.fromhex(p['new']),'Limite 0x1A–0x1D')],'patches/mcu/position.csv')
    assert fw.sha(fw.apply(data,[position])[0x1000:0x6b9c0])==p['patched_app_sha256']
    builds=fw.ROOT/'builds'
    dds=load(builds/'dds-13/patch.json')
    cal=load(builds/'dds-cal/manifest.json')['patches'][0]
    for name,specs in [('trigger-exp',[trigger]),('position-exp',[position]),
                       ('combined-exp',[trigger,position,dds,cal])]:
        result=fw.apply(data,specs)
        assert fw.apply(result,specs,True)==data
        fw.build(builds/name,result,specs)
        for spec in specs:
            (builds/name/(spec['id']+'.json')).write_text(json.dumps(spec,indent=2))
if __name__=='__main__':assemble()
