.syntax unified
.thumb
.cpu cortex-m33
.text
// Substitui o trecho de 34 bytes entre LDRB e B.W nos dois caminhos.
cmp r0,#8
it lo
movlo r0,#8
cmp r0,#247
it hi
movhi r0,#247
str r0,[r5,#-4]
1:
ldr r0,[r5]
lsls r0,r0,#28
bpl 1b
ldr r0,[r5,#-4]
.rept 4
nop
.endr
