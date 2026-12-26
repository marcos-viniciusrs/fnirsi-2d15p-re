#!/usr/bin/env python3
"""Ensaios com padrões sintéticos e inicialização parcial. Sem executar ROM nem sistema."""
from mcu import *

def initial(em):
    # 0x31DF0(0) inicializa as preferências; interrompe antes da chamada à ROM.
    em.run(0x31df0,0,limit=45000,stop=0x2140e+BIAS)
    if em.pc!=0x2140e+BIAS:raise RuntimeError(em.status)
    blob=bytes(em.u.mem_read(S,0x1000))
    (OUT/'default_state.bin').write_bytes(blob)
    save(OUT/'defaults_writes.json',[(hex(p-BIAS),hex(a-S),s,v)for p,o,a,s,v in em.memlog if o=='W' and S<=a<S+0x1000])
    return blob
def setup(em):
    # Executa bloco a partir da definição de r2 (SPI0). Premissas do entorno, sem inferir configuração prévia.
    # Os registradores transitórios dos outros periféricos só fornecem áreas mapeadas e não integram o resultado.
    regs=[0,0,0,0x40000008,0,0,0x40041804,0x40040004,0x40040804,0x400a0030,0,0x40002000]
    em.run(BIAS+0x22dc4,*regs,stop=BIAS+0x236d4)
    assert em.pc==0x236d4+BIAS
    li=[dict(pc=hex(p),offset=hex(p-BIAS),addr=hex(a),size=s,value=hex(v))for p,o,a,s,v in em.traffic
        if o=='W' and a in [GPIO,GPIO+4,0x400a0080,0x400a0380,0x40000008,SPI,SPI+12,SPI+16] and p-BIAS>=0x23500]
    writecsv(OUT/'spi_setup.csv',li)
    v=int.from_bytes(em.u.mem_read(SPI,4),'little')
    print('SPI',hex(v),'size',1+(v>>4&15),'mode',v>>8&3,'master',v>>12&1,'dma',v>>14&3,'lsb_first',v>>28&1)
def tx(em):return [v[-1][1]&255 for v in em.transfers() if len(v)==2]
def gather(em,cmd,config,rx=(0,)):
    em.run(DISPATCH,cmd,mem=config,rx=rx,limit=100000 if cmd in (0x26,0x6d,0x1a,0x24) else 20000)
    return tx(em)
def run():
    em=Emu(trace=False)
    setup(em);defaults=initial(em)
    basic=json.loads((OUT/'probes.json').read_text())
    keys=[it['cmd']for it in basic if any(len(f)>=2 for f in it['frames'])and not it['status'].endswith('4144')]
    samples=[];diff=[];influence=[];controls=defaultdict(dict)
    for k in keys:
        for name,d in [('zero',b'\0'*len(defaults)),('default',defaults),('rx_12_34',defaults),('rx_ramp',defaults)]:
            rx=(0,0x12,0x34) if name=='rx_12_34' else tuple(range(1,256)) if name=='rx_ramp' else (0,)
            vals=gather(em,k,{S:d},rx)
            samples.append(dict(id=name,cmd=k,status=em.status,frames=em.transfers(),refs=em.memlog,io=em.spilog))
            if name=='default':
                print(f'{k:02X}',em.status,em.text()[:32]+('…' if len(em.text())>32 else ''),end='; ')
        if k==0x8c or not tx(em):continue
        old=gather(em,k,{S:defaults})
        keys_read=list(dict.fromkeys((a,z)for pc,o,a,z,v in em.memlog if o=='R' and a>=S and a<S+0x1000 and a!=S+0x2f))
        for addr,z in keys_read:
            off=addr-S
            tests=[0,1,2,3,4,5,7,8,9,10,12,15,16,17,20,24,30,31,32,50,63,64,99,100,127,128,200,254,255]
            if z>1:tests+=[256,1000,0x1234,0x8000,0xffff]
            if z>2:tests+=[1000000,0x12345678,0x80000001,0xffffffff]
            if k in (0x24,0x26,0x1a) and off in (1,0x20,0x24,0x430,0x434,0x438,0x43c):tests=[0,1,5,10,16,20,30] if off==1 else [0,1,100,200,0xffffffff]
            delta=[0]*len(old)
            changes=set()
            for v in tests:
                # O catálogo indica o domínio de teste, não uma faixa aceita pelo equipamento.
                val=gather(em,k,{S:defaults,addr:word(v,z)})
                if em.status!='ret' or len(val)!=len(old):
                    diff.append([k,off,z,v,em.status,'shape']);continue
                if val!=old:
                    changes.add(v)
                    for i in range(len(val)):delta[i]|=val[i]^old[i]
                diff.append([k,off,z,v,em.status,' '.join(f'{j:02X}' for j in val)])
            influence.append(dict(cmd=f'{k:02X}',offset=f'{off:X}',bytes=z,base=int.from_bytes(defaults[off:off+z],'little'),
              tx_default=' '.join(f'{j:02X}'for j in old),tx_mask_observed=' '.join(f'{j:02X}'for j in delta),n_test=len(tests),n_changed=len(changes)))
    save(OUT/'samples.json',samples)
    writecsv(OUT/'influence.csv',influence)
    with open(OUT/'sweep.csv','w',newline='')as f:
        w=csv.writer(f);w.writerow(['cmd','data_offset','bytes','injected','status','tx_lsb_order']);w.writerows(diff)
    print('\nvariações',len(diff),'campos',len(influence),'falhas',sum(r[4]!='ret'for r in diff))
    # Leitura longa: teste isolado do laço, eco das duas fases via registrador DATA emulado.
    test=Emu(ramtrace=False)
    test.u.mem_write(0x40041030,word(128))
    test.u.mem_write(0x80080000,b'\x55'*(2*400*243))
    def reply(e):
        n=e.reads
        return [0,0,0x12,0x34,0x56,0x78][n] if n<6 else (n&255)
    # Para evitar instrumentar cada STR da tela, mede o primeiro percurso completo e a borda do laço.
    test.run(DISPATCH,0x5a,rx=reply,limit=30000,stop=BIAS+0x4120)
    data=bytes(test.u.mem_read(0x80080000,400*2+8))
    save(OUT/'image_line.json',dict(stop=ad(test.pc),status=test.status,reads=test.reads,selection=test.text()[:14],first_words=data[:12].hex(),last_words=data[792:].hex(),row_register=test.u.reg_read(R[10])))
    print('loop',ad(test.pc),test.reads,'writes',data[:8].hex(),data[-8:].hex())
    row={'uart3_tx_ready':1,'gpioc7':1,'SPI_STAT':'0x0E','SPI0_data_size':8,'clock':'unknown','processor':'Cortex-M33 model','ram':'zero/default/perturbed','bases':{'BIN':OFF,'APP_VA':VA,'S':S}}
    save(OUT/'conditions.json',row,True)
if __name__=='__main__':run()
