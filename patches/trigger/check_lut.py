"""Verifica a melhor mutação unitária e registra o motivo de sua rejeição."""
import sys
import json
from apply import HERE
from search import evaluate, expected, desired
sys.path.insert(0,str(HERE.parent))
import firmware as fw

changes=fw.lut('x7y56','1.LUT0',0xccc4)
assert len(changes)==1
spec=fw.make('TRG-05-RISE-27',changes,['patches/trigger/mutations.csv','patches/trigger/init.csv'])
old=fw.STOCK.read_bytes()
new=fw.apply(old,[spec])
assert fw.apply(new,[spec],True)==old
out,unused=evaluate(('x7y56.F2','f',1))
mask=(1<<131072)-1
assert (out>>131072)==(expected>>131072)
assert (out^expected).bit_count()==2048
assert (out^desired).bit_count()==1987
assert ((out^desired)&mask).bit_count()==1964
print('REJEITADA: 1964 divergências na subida, 23 na descida')
print('T=0, modo 00: 249 originalmente, 121 na mutação, 0 na saturação')
print(spec['patches'],spec['integrity'])
