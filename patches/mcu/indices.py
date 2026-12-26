"""Modelo diferencial do caminho 0x8C em APP 2.x, para índices de 0 a 2.000.000."""
import argparse

def indices(first, second, field428, field42b):
    if not all(0 <= value <= 2000000 for value in (first, second)):
        raise ValueError("Índice fora da faixa estudada")
    if not all(0 <= value <= 255 for value in (field428, field42b)):
        raise ValueError("Campos de um byte")
    if field428 != 2 and field42b >= 22:
        second = 25000
    diff = second - first
    gap = diff if diff > 0 else 50000 if diff == 0 else diff % 50000
    total = first + second
    if total > 2000000:
        total -= 2000000
    elif total > 0:
        total = (total - 1) % 50000 + 1
    return max(0, gap - 1), max(0, total - 1)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('first','second','field428','field42b'):
        parser.add_argument(key,type=lambda x:int(x,0))
    pair = indices(**vars(parser.parse_args()))
    for reg, value in zip((0x94,0x98),pair):
        print(hex(reg),value,value.to_bytes(4,'little').hex(' '))
