# Directivas mal formadas o fuera de lugar.
        .word 5                 # .word fuera del segmento de datos
        .data
a:      .word                   # falta el valor
b:      .byte 256               # no cabe en un byte
c:      .half 1, x              # el valor debe ser un número
d:      .string hola            # faltan las comillas
e:      .espacio 4              # la directiva no existe
        addi x1, x0, 1          # instrucción en el segmento de datos
        .text 5                 # .text no recibe operandos
