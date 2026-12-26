"""Emulação dos dois caminhos 0x05 e regressão dos outros seletores."""
from apply import *
from mcu import Emu, FULL, APP, OFF, DISPATCH, S

mod = transform(FULL)
assert transform(mod, True) == FULL
assert mod[0x6c000:] == FULL[0x6c000:]
orig, patch = Emu(), Emu(mod[OFF:OFF+len(APP)])
for path in (0,1):
    for n in range(256):
        mem = {S+0x2f:bytes([path]), S+0x18:bytes([n]), S+0x42a:bytes([n])}
        for em, expected in ((orig,n),(patch,min(247,max(8,n)))):
            assert em.run(DISPATCH,5,mem=mem) == 'ret'
            assert em.text() == f'05 {expected:02X}'
print('PASS 512 casos de SPI 05 nos dois caminhos, aplicação e reversão')
for path in (0,1):
    for selector in range(256):
        if selector == 5:
            continue
        mem = {S+0x2f:bytes([path])}
        def run(em):
            status = em.run(DISPATCH,selector,mem=mem)
            return status,em.r0,em.text(),em.memlog
        assert run(orig) == run(patch), (path,selector)
print('PASS 510 comparações dos demais seletores com RAM sintética')
(HERE/'manifest.json').write_text(json.dumps(manifest(FULL),indent=2)+'\n')
