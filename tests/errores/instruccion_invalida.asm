# El mnemónico no es una instrucción RV32I ni una pseudoinstrucción.
    addi x1, x0, 1
    mul  x1, x2, x3         # mul no pertenece a RV32I
    foo  x1
