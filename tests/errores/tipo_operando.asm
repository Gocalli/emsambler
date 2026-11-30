# Tipo de operando equivocado.
    addi x1, x2, x3         # addi espera un inmediato
    slli x1, x2, t0         # el desplazamiento debe ser un número
    li   t0, t1             # li espera un inmediato
    add  x1, x2, 5          # add espera un registro
