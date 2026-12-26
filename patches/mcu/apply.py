"""Aplica ou reverte exclusivamente em cópia de APP. Não empacota firmware."""
from pathlib import Path
from hashlib import sha256
import argparse,json

def convert(data, reverse):
    key, other = ('patched_app_sha256','app_sha256') if reverse else ('app_sha256','patched_app_sha256')
    source,target = ('new','old') if reverse else ('old','new')
    manifest=json.loads(Path(__file__).with_name('manifest.json').read_text())
    digest=sha256(data).hexdigest()
    item=next((entry for entry in manifest['changes'] if entry[key]==digest),None)
    if not item:raise ValueError('APP desconhecida ou já processada')
    start=item['app_offset']
    before=bytes.fromhex(item[source])
    after=bytes.fromhex(item[target])
    end=start+len(before)
    if data[start:end]!=before or len(before)!=len(after):raise ValueError('Trecho incompatível')
    result=data[:start]+after+data[end:]
    if sha256(result).hexdigest()!=item[other]:raise ValueError('Hash do resultado diverge')
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('dest',type=Path)
    parser.add_argument('--reverse',action='store_true')
    args=parser.parse_args()
    data=convert(args.source.read_bytes(),args.reverse)
    with args.dest.open('xb') as output:output.write(data)
