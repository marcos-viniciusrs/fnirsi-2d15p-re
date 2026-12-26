"""Complemento versionado do mapa original, sem modificar a evidência anterior."""
from pathlib import Path
import csv,json
here=Path(__file__).resolve().parent
reports=here.parents[1]/'reports'
with (reports/'registradores.csv').open() as f:
    rows=list(csv.DictReader(f))
fields=list(rows[0])
updates={int(x['address'],16):x for x in rows}
for addr,desc,formula in [(1,'Base de tempo','S[1] | (S[0]<<5), 5 bits capturados, S[0] 0=10K 1=100K 2=1M'),(2,'Modo, borda, canal e opções','S[2]<<6 | S[3]<<4 | S[4]<<3 | (S[3C2]>>5 & 4), modo 0 Auto 1 Normal 2 Single')]:
    updates[addr].update(meaning=desc,formula=formula,trace='patches/trigger/modes.csv',confidence='alta')
updates[1]['trace']='patches/mcu/depth.csv'
updates[5].update(meaning='Limiar de trigger',formula='S+0x18 se S+0x2F ativo, senão S+0x42A',trace='patches/trigger/test.log',confidence='alta')
for addr,counter in [(0x28,'L225'),(0x2a,'L211'),(0x35,'L160'),(0x37,'L177')]:
    for bit in range(2):
        updates[addr+bit].update(command=hex(addr),logical_bits=16,byte_order='BE',byte_lsb0=1-bit,
              meaning=f'{counter}[31:16]',formula='Terceiro byte recebido, parte alta primeiro',trace='patches/acquisition/measure.csv',source='Thumb+TX+MISO')
for e in json.loads((here/'image.json').read_text()):
    addr=int(e['address'],16)
    row={k:''for k in fields}
    row.update(address=hex(addr).upper().replace('0X','0x'),command='0x5A',direction='R',payload_bits=8,
       logical_bits=e['data']*8,byte_order='byte',wire='SPI0 1+1, 8 clocks/byte',mode=3,
       selector_pc_bin=e['start'],data_store_pc_bin=hex(int(e['start'],16)+2),dummy_tx='FF',ram=f'ptr(S+0x3EC)+{e["offset"]}',
       meaning='Bloco após captura, condicional',formula=f'{e["data"]} byte(s) após 2 transferências',confidence='alta',
       source='Thumb+Unicorn',trace='patches/acquisition/image.json')
    updates[addr]=row
with (reports/'registradores_v34.csv').open('w') as f:
    writer=csv.DictWriter(f,fieldnames=fields)
    writer.writeheader()
    writer.writerows(updates[k] for k in sorted(updates))
print('Registros',len(updates))
