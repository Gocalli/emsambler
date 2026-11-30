# Registros que no existen.
    add x32, x1, x2         # solo hay x0 a x31
    add t7, x1, x2          # los temporales llegan hasta t6
    lw  x1, 4(x40)          # también dentro de un acceso a memoria
