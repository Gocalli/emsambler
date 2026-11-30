# Número de operandos equivocado.
    add   x1, x2            # falta un operando
    add   x1, x2, x3, x4    # sobra un operando
    mv    t0                # pseudoinstrucción con un operando de menos
    ecall x1                # ecall no lleva operandos
    add   x1, x2, x3        # correcta
