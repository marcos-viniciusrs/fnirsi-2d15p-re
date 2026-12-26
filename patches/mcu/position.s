.syntax unified
.thumb
.text
@ r1:r0 = posição dividida. r4 = S+2F. r2 = sinal e magnitude.
@ Só usar ±198 se o MCU solicitar a limitação da FPGA pelo bit 4 de 0x09.
ldrb.w r3, [sb, #0x3de]
cmp r1, #0
bmi negative
mov r2, r0
cbz r4, done
movs r4, #198
cbz r3, positive_compare
adds r4, #1
positive_compare:
cmp r1, #0
bne positive_limit
cmp r2, r4
bls done
positive_limit:
mov r2, r4
b done
negative:
rsbs r2, r0, #0
cbz r4, set_sign
cbnz r3, set_sign
cmn r1, #1
bne negative_limit
cmp r2, #198
bhi negative_limit
cbnz r2, set_sign
negative_limit:
movs r2, #198
set_sign:
orr.w r2, r2, #0x80000000
done:
