.syntax unified
.thumb
.text
@ BIN 2.7 0x5654. O bloco original recebe sl=A, fp=B, sb=S.
@ Não tocar em r4 (clock), r5 (SPI), r8 (limite de espera).
@ r6=N em endereços, fornecido pela compilação para cada opção de menu.
ldrb.w r1, [sb, #0x428]
ldrb.w r2, [sb, #0x42b]
ldrb.w r3, [sb]
cmp r3, #2
it hi
movhi r3, #0
adr r6, lengths
ldr.w r6, [r6, r3, lsl #2]
cmp r1, #2
beq use_trigger
cmp r2, #22
it hs
lsrhs.w fp, r6, #1
use_trigger:
@ A tem 28 bits incluindo sinal. B é o índice de evento ou o centro.
sbfx sl, sl, #0, #28
sub.w fp, fp, #1
sub.w r1, fp, sl
add.w fp, fp, sl
@ SDIV trunca em direção a zero. Converter os restos para [0,N).
sdiv r0, r1, r6
mls r1, r0, r6, r1
cmp r1, #0
it mi
addmi r1, r6
sdiv r0, fp, r6
mls fp, r0, r6, fp
cmp fp, #0
it mi
addmi fp, r6
@ Os transmissores originais já decrementam valores positivos.
adds r1, #1
add.w fp, fp, #1
b.w emit_94
.balign 4
lengths:
.word N0, N1, N2
.word 0x7ab71337
.org (0x5932 - 0x5654)
emit_94:
@ MULTI preserva fp. O laço de espera e GPIO entre os envios é o original.
.org (0x597c - 0x5654)
str r2, [r1]
mov r0, fp
b.w emit_98
.org (0x7cd8 - 0x5654)
emit_98:
nop
