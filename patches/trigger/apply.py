"""Compõe ou reverte exclusivamente o patch de limite de trigger da v2.7."""
from pathlib import Path
import argparse
import hashlib
import json

HERE = Path(__file__).resolve().parent
BASE_SHA = 'f35ff1a06f6b295d22b8982c58bb6fc8a02228ff8927e32790f21219e11433ae'
ORIG = bytes.fromhex('45f8040c2868000709d4286800075cbf28685fea007002d428680007f2d555f8040c')
NEW = (HERE / 'clamp.bin').read_bytes()
OFFSETS = (0x49fa, 0x5998)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def transform(data, reverse=False):
    old, new = (NEW, ORIG) if reverse else (ORIG, NEW)
    if len(old) != len(new):
        raise ValueError('Tamanhos divergentes')
    if any(data[off:off+len(old)] != old for off in OFFSETS):
        raise ValueError('Assinatura do trecho incompatível')
    result = bytearray(data)
    for off in OFFSETS:
        result[off:off+len(old)] = new
    if digest(result if reverse else data) != BASE_SHA:
        raise ValueError('Versão ou combinação de patches incompatível')
    return bytes(result)

def manifest(data):
    mod = transform(data)
    return dict(id='TRG-05-CLAMP-27',version='2.7.0.7',dependency='BIN original',source_sha256=BASE_SHA,
                result_sha256=digest(mod),evidence=['reports/aquisicao_trigger.md','patches/trigger/test.log'],
                effect='SPI 0x05 limitado a 8..247 em ambos os caminhos',lut_changes=[],
                regions=[dict(bin_offset=hex(off),va=hex(off+0x11000),original=ORIG.hex(),patched=NEW.hex(),
                              xor=bytes(a^b for a,b in zip(ORIG,NEW)).hex()) for off in OFFSETS])

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--reverse',action='store_true')
    args = parser.parse_args()
    data = args.input.read_bytes()
    result = transform(data,args.reverse)
    with args.output.open('xb') as fp:
        fp.write(result)
    print(digest(result))
