# El valor no cabe en los bits del formato.
    addi x1, x2, 4096       # 12 bits con signo: [-2048, 2047]
    addi x1, x2, 0x7FF      # correcta: 2047
    addi x1, x2, -2049
    slli x1, x2, 32         # 5 bits: [0, 31]
    lw   x1, 2048(x2)       # desplazamiento de 12 bits
    lui  t0, 0x100000       # 20 bits: [0, 0xFFFFF]
    li   t0, 0x1FFFFFFFF    # no cabe en 32 bits
