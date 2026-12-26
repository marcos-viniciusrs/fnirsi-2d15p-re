"""Referências de EG4 públicas. Identifica seções integrais, sem usar bitstreams modificados de FNIRSI."""
from route import *
import hashlib
def references():
    for a in csv.DictReader((ARC/'reference.csv').open()):
        if a['used']=='1':yield a
def main():
    rows=[];hashes=set()
    source=BASE/'repositories'
    files=sorted((source/'Tang_FPGA_Examples').rglob('*.bit'))+sorted((source/'ref').rglob('*.bit'))
    for p in files:
        if 'fnirsi' in str(p.relative_to(source)).lower():continue
        b=p.read_bytes()
        try:
            if not b.startswith(b'#'):raise ValueError('não .bit com cabeçalho')
            h,fs,es=parse(b)
            d=b''.join(z for o,z in fs)
            sha=hashlib.sha256(d).hexdigest()
            ok=h['f0']['payload']=='0a014c35' and sha not in hashes
            folder='reference/'+p.stem if 'Tang_FPGA_Examples' in p.parts else 'ref/'+sha[:10]
            if ok:
                hashes.add(sha)
                dest=OUT/folder;dest.mkdir(exist_ok=True,parents=True)
                (dest/'cram.bin').write_bytes(d)
                for o,a,z in es:
                    if a>=256:(dest/f'ED{a:04X}.bin').write_bytes(z)
            rows.append(dict(path=str(p.relative_to(BASE)),folder=folder,idcode=h['f0']['payload'],td=re.search(br'Version:\s*([^\r\n]+)',b[:160])[1].decode(),
                      n_ed=len(es),ad_pll=','.join('%04X'%a for o,a,z in es if a>=256),cram_sha256=sha,used=int(ok)))
        except Exception as e:print('Skip',p.name,repr(e))
    writecsv(ARC/'reference.csv',rows)
    print(len(rows),'parsed, active EG4S20',len(hashes),Counter(i['idcode']for i in rows))
if __name__=='__main__':main()
