#!/usr/bin/env python3
"""Gera mapa lógico incluindo seletores internos (subcomandos) e regiões de RAM tocadas.
Cada endereço recebe o sentido da *carga útil*, não da seleção nem de todos os clocks SPI."""
from mcu import *
from math import floor
PURPOSE={
1:('Base de tempo e opção S+0','média'),
2:('Controle composto, campos S+2..4 e S+3C2','baixa'),
3:('Controle composto, campos S+5..9','baixa'),
4:('Controle composto, campos S+A..D','baixa'),
5:('Nível de trigger ou posição em S+18, com alternativa S+42A','média'),
8:('Controle composto S+28..2B','baixa'),
9:('Estado, opções e forma de atualização','baixa'),
0xa:('Parâmetro S+47','baixa'),0xb:('Escala de S+48','baixa'),0xc:('Escala de S+49','baixa'),0xd:('Escala de S+4A','baixa'),
0xe:('Posição provável de um traço, S+45','média'),0xf:('Posição provável do outro traço, S+46','média'),
0x10:('Palavra de sintonia do gerador calculada em S+454','alta'),
0x14:('Ciclo ativo do gerador, S+458','alta'),0x15:('Amplitude do gerador, S+459','alta'),
0x16:('Ativação e forma de onda do gerador','alta'),0x17:('Escalas verticais, dois nibbles de S+2C','alta'),
0x1a:('Posição temporal com sinal e escala da base de tempo','alta'),
0x22:('Reenvio do valor S+2C8 lido em 67/68','alta'),
0x24:('Posição em relação a 200, S+430/434','média'),0x26:('Posição em relação a 200, S+430..43C','média'),
0x28:('Bloco de medidas ou estado, RAM S+4B..6C','alta'),
0x60:('Resposta comparada com 1000 e gestão de evento','média'),
0x61:('Estado copiado para S+44 sob condição','média'),
0x62:('Atualização parcial de S+E2E','média'),
0x67:('Byte alto de S+2C8','alta'),0x68:('Byte baixo de S+2C8','alta'),
0x6c:('Byte alto da posição em S+438','média'),0x6d:('Byte baixo e conversão centrada em 200','média'),
0x86:('Transformação de S+444','baixa'),0x88:('Transformação de S+448','baixa'),
0x8a:('Parâmetro dependente da base de tempo','média'),
0x8c:('Par de índices de 32 bits usado no cálculo de 94 e 98','alta'),
0x94:('Distância modular calculada pelo MCU após 8C, menos 1 se positiva','alta'),
0x98:('Segundo índice modular calculado pelo MCU após 8C, menos 1 se positivo','alta'),
0x5a:('Leitura de linha de imagem para 0x80080000, espera C7','alta'),
0x5b:('Nova seleção após captura de imagem, caminho condicional','média')
}
for a in (0x1e,0x1f,0x20,0x21):PURPOSE[a]=(f'Parâmetro S+{a-0x1e+0x2c4:X}','baixa')
for a in (0x63,0x64,0x65,0x66,0x6e,0x6f,0x70,0x71):PURPOSE[a]=(f'Byte de retorno em S+{(a-0x63 if a<=0x66 else a-0x6e+4)+0x3ba:X}','média')
for a in (0x76,0x78,0x7a,0x7c,0x7e,0x80,0x82,0x84,0x9c,0x9e,0xa0,0xa2):PURPOSE[a]=('Coeficiente de calibração indexado pela escala vertical','média')
def definition(a):
    return {0x10:'trunc((u31(S+454) * (1000 se b31=1 senão 1) * 8192) / 238.0438424021515), saturação observada em FFFFFFFF',
      0x14:'trunc(S[458] * 2.56)',0x15:'trunc(S[459] * 8.5)',0x16:'(S[450]<<7) | S[451]',0x17:'S[2C], CH1 baixo e CH2 alto (hipótese de ordem)',
      0x1a:'int64(S+20) / (10**(t//3) * [1,2,4][t%3]), t=S[1], limite superior 199 se S[2F]!=0, codificação sinal/magnitude',
      0x28:'cada selector + FF + FF, terceiro byte recebido em S+4B+i',
      0x8c:'palavras MSB primeiro, 8C..8F e 90..93, janela com constantes 50000 e 2000000',
      0x5a:'400 palavras por passagem, MSB primeiro, 396..399 depois 0..395, stride 800'}.get(a,'')
def run():
    samples=json.loads((OUT/'samples.json').read_text())
    ref={r['cmd']:r for r in samples if r['id']=='default'}
    ramp={r['cmd']:r for r in samples if r['id']=='rx_ramp'}
    zero={r['cmd']:r for r in samples if r['id']=='zero'}
    influence=defaultdict(list)
    with open(OUT/'influence.csv')as f:
        for r in csv.DictReader(f):influence[int(r['cmd'],16)].append(r)
    results=[];groups=[]
    for k,entry in sorted(ref.items()):
        assert entry['status']=='ret',(k,entry['status'])
        seq=entry['frames']
        pos=0
        while pos<len(seq):
            head=seq[pos][0][1]
            rd=len(seq[pos])==3
            length={0x8c:4,0x90:4,0x94:4,0x98:4}.get(head,1 if rd else len(seq))
            group=seq[pos:pos+length]
            label,cf=PURPOSE[head if head in (0x94,0x98) else k]
            dk=head if head in (0x94,0x98) else k
            direct=[]
            ops=ramp[k]['refs']
            for pc,op,addr,z,val in ops:
                if S<=addr<S+0x1000 and op==('W' if rd else 'R') and addr!=S+0x2f:
                    direct.append(f'S+0x{addr-S:X}/{z}')
            contexts='|'.join(dict.fromkeys(direct))
            groups.append(dict(cmd=f'0x{k:02X}',first=f'0x{head:02X}',last=f'0x{head+length-1:02X}',bits=8*length,
              direction='R' if rd else 'W',order=('BE' if rd else 'LE') if length>1 else 'byte',meaning=label,confidence=cf))
            for j,frame in enumerate(group):
                a=frame[0][1];refdata=frame[1]
                assert head+j==a and len(frame)==(3 if rd else 2) and (not rd or all(z[1]==255 for z in frame[1:]))
                mask=0
                for item in influence[k]:
                    vals=item['tx_mask_observed'].split()
                    if len(vals)>j:mask|=int(vals[j],16)
                width=8*length
                if rd and k==0x28:contexts=f'S+0x{0x4b+a-k:X}/1'
                if k==0x8c:contexts='Rx 8C..93, S+428, S+42B' if not rd else 'registros do núcleo'
                if rd and k in (0x67,0x68,0x6c,0x6d,0x63,0x64,0x65,0x66,0x6e,0x6f,0x70,0x71):
                    width=16 if k in (0x67,0x68,0x6c,0x6d) else 32
                if k in (0x63,0x64,0x65,0x66,0x6e,0x6f,0x70,0x71):width=8 # adjacência em RAM não demonstra palavra
                order=('BE' if rd else 'LE') if length>1 else 'byte'
                if width==16 and rd:order='BE'
                byte=length-1-j if rd else j
                if rd and width==16:byte=int(k in (0x67,0x6c))
                tests=[r['frames'][pos][1][1]&255 for r in (zero[k],entry,ramp[k]) if len(r['frames'])>pos and len(r['frames'][pos])>1]
                if k==0x8c and not rd:mask=None
                txoff=hex(refdata[0])
                rxff=[p for p,o,addr,z,v in entry['io'] if o=='R' and addr==SPI+4]
                eidx=sum(len(f)for f in seq[:pos+j+1])-1
                results.append(dict(address=f'0x{a:02X}',command=f'0x{k:02X}',direction='R' if rd else 'W',payload_bits=8,
                    logical_bits=width,byte_lsb0=byte,byte_order=order,wire='SPI0 1+1, 8 clocks/byte',mode=3,selector_pc_bin=hex(frame[0][0]),
                    data_store_pc_bin=txoff,read_pc_bin=hex(rxff[eidx]-BIAS) if rd else '',dummy_tx='FF FF' if rd else '',
                    tx_sim_default=f'{refdata[1]&255:02X}' if not rd else '',tx_variation_sample='' if rd or mask==None else f'{mask:02X}',
                    tx_examples='' if rd else '|'.join(f'{v:02X}' for v in sorted(set([refdata[1]&255,*[r["frames"][pos+j][1][1]&255 for r in (zero[k],ramp[k]) if len(r["frames"])>pos+j and len(r["frames"][pos+j])==2]]))),
                    ram=contexts,meaning=label,formula=definition(dk),confidence=cf,source='Thumb+Unicorn',trace=f'samples.json cmd={k} default,rx_ramp'))
            pos+=length
    writecsv(OUT/'groups.csv',groups)
    # Entradas de imagem têm enquadramento diferente do mapa normal.
    for a in (0x5a,0x5b):
        r=dict.fromkeys(results[0],'')
        r.update(address=f'0x{a:02X}',command='0x5A?',direction='R' if a==0x5a else '?',payload_bits=16 if a==0x5a else '',
          logical_bits=6400 if a==0x5a else '',byte_order='BE' if a==0x5a else '',wire='SPI0 1+1, 8 clocks/byte',mode=3,
          selector_pc_bin='0x4196' if a==0x5a else '0x44a6 (MOV)',data_store_pc_bin='0x41e4' if a==0x5a else '',
          read_pc_bin='0x4378/0x4344' if a==0x5a else '',dummy_tx='FF' if a==0x5a else '',ram='0x80080000' if a==0x5a else '',
          meaning=PURPOSE[a][0],formula=definition(a),confidence=PURPOSE[a][1],source='Thumb+linha' if a==0x5a else 'Thumb',trace='image_line.json' if a==0x5a else 'linear.lst')
        results.append(r)
    results.sort(key=lambda r:r['address'])
    assert len({r['address'] for r in results})==len(results)
    writecsv(BASE/'reports/registradores.csv',results)
    print(len(ref),'entradas do despachante com dados,',len(results),'seletores incluindo imagem',Counter(r['direction'] for r in results))
if __name__=='__main__':run()
