# Directivas y etiquetas del segmento de datos.
# Los datos empiezan en 0x10000000; al lado de cada etiqueta está la
# dirección que le corresponde. El contenido de los datos no va en el .hex.

        .data
numero: .word 0x12345678, -1        # 0x10000000 (2 palabras = 8 bytes)
corto:  .half 1, 2, 3               # 0x10000008 (3 medias palabras = 6 bytes)
letra:  .byte 0xFF                  # 0x1000000E (1 byte)
texto:  .string "hola # no: es"     # 0x1000000F (13 letras + el 0 final = 14 bytes)
salto:  .string "a\n"               # 0x1000001D (\n es un solo byte: 2 + 1 = 3 bytes)
final:  .word 0                     # 0x10000020

        .text
main:   la   t0, numero
        lw   t1, numero
        lh   t2, corto
        lb   t3, letra
        la   a0, texto
        la   a1, salto
        sw   t1, final, t0
fin:    j    fin

        .data
extra:  .byte 1, 2                  # 0x10000024: los datos continúan donde iban

        .text
        la   a2, extra              # el código también continúa donde iba
