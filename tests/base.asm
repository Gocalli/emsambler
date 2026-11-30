# Todas las instrucciones base de RV32I (39), una por línea.
# Usa registros por número y por nombre ABI, e inmediatos en decimal,
# hexadecimal y binario, incluidos los límites de cada rango.

inicio:
    # Tipo R
    add   x1, x2, x3
    sub   x4, x5, x6
    sll   x7, x8, x9
    slt   x10, x11, x12
    sltu  x13, x14, x15
    xor   x16, x17, x18
    srl   x19, x20, x21
    sra   x22, x23, x24
    or    x25, x26, x27
    and   x28, x29, x30

    # Tipo I: aritméticas
    addi  a0, a1, -1
    slti  a2, a3, 2047
    sltiu a4, a5, -2048
    xori  a6, a7, 0xFF
    ori   s2, s3, 0b1010
    andi  s4, s5, 0x7FF

    # Tipo I: desplazamientos
    slli  t0, t1, 0
    srli  t2, t3, 31
    srai  t4, t5, 17

    # Tipo I: cargas
    lb    s0, 0(sp)
    lh    s1, -4(gp)
    lw    ra, 2047(tp)
    lbu   t6, (fp)              # desplazamiento omitido: se asume 0
    lhu   zero, -2048(x31)

    # Tipo S
    sb    s6, 1(s7)
    sh    s8, -2(s9)
    sw    s10, 2044(s11)

    # Tipo I: otras
    jalr  ra, 8(t0)
    ecall
    ebreak

medio:
    # Tipo B: saltos hacia atrás y hacia adelante
    beq   a0, a1, inicio
    bne   a0, a1, fin
    blt   a0, a1, medio
    bge   a0, a1, fin
    bltu  a0, a1, inicio
    bgeu  a0, a1, fin

    # Tipo U
    lui   t0, 0x12345
    auipc t1, 0xFFFFF

    # Tipo J
    jal   ra, inicio
fin:
    jal   zero, fin
