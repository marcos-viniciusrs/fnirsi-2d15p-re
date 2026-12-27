"""Módulo circular configurável para os dois índices MCU. Não conecta hardware."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import firmware

def lengths(words):
    result=(words,)*3 if isinstance(words,int) else tuple(words)
    if len(result)!=3 or any(type(v) is not int or not 2<=v<=1<<21 or v%2 for v in result):
        raise ValueError("Informe um tamanho par ou três tamanhos pares de 2 a 2^21")
    return result

def model(a,b,mode,base,n):
    a=((a+(1<<27))%(1<<28))-(1<<27)
    if mode!=2 and base>=22:
        b=n//2
    return ((b-a-1)%n,(b+a-1)%n)

def assemble(name,defines):
    with tempfile.TemporaryDirectory() as tmp:
        obj=Path(tmp)/'patch.o'
        out=Path(tmp)/'patch.bin'
        subprocess.run(['clang','-target','armv8m.main-none-eabi','-mcpu=cortex-m33',
                        '-x','assembler-with-cpp',*[f'-D{k}={v}' for k,v in defines.items()],
                        '-c',HERE/name,'-o',obj],check=True)
        subprocess.run(['llvm-objcopy','-j','.text','-O','binary',obj,out],check=True)
        return out.read_bytes()

@lru_cache(maxsize=32)
def fragments(ns):
    blob=assemble('ring.s',dict(zip(('N0','N1','N2'),ns)))
    tag=struct.pack('<4I',*ns,0x7ab71337)
    if blob.count(tag)!=1:raise ValueError("Tabela não encontrada")
    end=blob.index(tag)+12
    if end>=0x5932-0x5654:raise ValueError("Código excede espaço disponível")
    second=0x597c-0x5654
    return ((0x5654,blob[:end]),(0x597c,blob[second:second+8]))

def ring_spec(words=50000):
    ns=lengths(words)
    label='-'.join(map(str,ns if len(set(ns))!=1 else ns[:1]))
    original=firmware.STOCK.read_bytes()
    parts=[firmware.entry(start,original[start:start+len(code)],code,desc)
           for (start,code),desc in zip(fragments(ns),(
               'Reduzir os dois índices de leitura por módulo assinado e usar N/2 em Roll.',
               'Preservar seleção por GPIO e encaminhar segundo índice calculado para 0x98.'))]
    spec=firmware.make('MCU-RING-'+label,parts,'reports/navigation.md e patches/navigation/ring.s')
    spec.update(pointer_moduli=list(ns),dependencies=['Anel FPGA com o mesmo número de endereços para cada opção.'],
                status='experimental, requer correspondência do tamanho do anel FPGA e validação física')
    return spec

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('dest',type=Path)
    cli.add_argument('words',type=int,nargs='+',help='N fixo ou três N por opção do menu, em endereços')
    args=cli.parse_args()
    spec=ring_spec(args.words[0] if len(args.words)==1 else args.words)
    with args.dest.open('x') as f:
        json.dump(spec,f,indent=2,ensure_ascii=False)
