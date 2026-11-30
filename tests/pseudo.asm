# Todas las pseudoinstrucciones del enunciado.

inicio:
    # De una instrucción
    nop
    mv    t0, t1
    not   t0, t1
    neg   t0, t1
    seqz  a0, a1
    snez  a0, a1
    sltz  a0, a1
    sgtz  a0, a1

    # Bifurcaciones contra cero
    beqz  t0, inicio
    bnez  t0, fin
    blez  t0, inicio
    bgez  t0, fin
    bltz  t0, inicio
    bgtz  t0, fin

    # Bifurcaciones con los operandos invertidos
    bgt   t0, t1, inicio
    ble   t0, t1, fin
    bgtu  t0, t1, inicio
    bleu  t0, t1, fin

    # Saltos
    j     inicio
    jal   fin
    jr    t0
    jalr  t0
    ret

    # li: una o dos instrucciones según el valor
    li    a0, 10                # cabe en 12 bits: addi
    li    a0, -2048             # límite inferior de 12 bits: addi
    li    a0, 0xFFFFFFFF        # equivale a -1: addi
    li    a0, 0x12345000        # parte baja 0: solo lui
    li    a0, 0x12345FFF        # hi = 0x12346, lo = -1: lui + addi
    li    a0, 2048              # hi = 1, lo = -2048: lui + addi

    # Con símbolo: siempre dos instrucciones
    la    t0, inicio
    la    t0, fin
    lb    t0, dato
    lh    t0, dato
    lw    t0, dato
    sb    t0, dato, t1
    sh    t0, dato, t1
    sw    t0, dato, t1
    call  fin
    tail  inicio

dato:
fin:
    ret
