# Programa de prueba: Suma descendente de 5 a 1 y guarda en memoria
main:
    addi sp, sp, -8       # Reserva espacio en la pila
    addi t0, zero, 5      # Contador = 5
    addi t1, zero, 0      # Acumulador = 0

bucle:
    add  t1, t1, t0       # acumulador += contador
    addi t0, t0, -1       # contador -= 1
    bne  t0, zero, bucle  # Repite mientras t0 != 0

    sw   t1, 0(sp)        # Guarda el resultado (15) en memoria
    lw   a0, 0(sp)        # Lee el resultado en el registro de retorno a0
    addi sp, sp, 8        # Libera la pila