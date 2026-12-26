"""Join the MCU address map to the FPGA decoders by address and direction."""
import csv
from collections import Counter
from subsystems import OUT, ROOT, load_v07, decode_spi_reads

def rows(path, key):
    with path.open() as f:
        data = list(csv.DictReader(f))
    result = {r[key]:r for r in data}
    assert len(result)==len(data)
    return result

if __name__ == '__main__':
    ffs, _, _, *maps = load_v07()
    _, signatures = decode_spi_reads(ffs,*maps)
    print('TX signatures',signatures)
    mcu = rows(ROOT/'reports/registradores.csv','address')
    wr = rows(OUT/'spi_write_regs.csv','addr')
    rd = rows(OUT/'spi_read_regs.csv','addr')
    old = rows(ROOT/'checkpoints/21/reconstruction/v07/spi_read_regs.csv','addr')
    delta = [a for a,r in rd.items() if a in old and r['data_sources']!=old[a]['data_sources']]
    print('changed source counts',len(delta),'of',len(rd),'MCU R',sum(mcu.get(a,{}).get('direction')=='R' for a in delta))
    result = []
    for a,m in mcu.items():
        d = m['direction']
        r = (wr if d=='W' else rd).get(a)
        if d=='?': status='direção aberta'
        elif not r: status='sem correspondência'
        elif d=='W': status='seletor W'
        elif int(r['is_default']): status='assinatura modal'
        else: status='assinatura distinta da modal'
        result.append(dict(address=a,direction=d,status=status,payload_bits=m['payload_bits'],
                           write_bits=wr.get(a,{}).get('bits',''),
                           tx_leaves=rd.get(a,{}).get('data_sources','') if d=='R' else '',
                           pc=m['selector_pc_bin'],meaning=m['meaning']))
    with (OUT/'spi_crosscheck.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=result[0])
        w.writeheader()
        w.writerows(result)
    print(Counter(r['status'] for r in result))
    for status in ('sem correspondência','assinatura modal'):
        print(status,[r['address'] for r in result if r['status']==status])
