# Ejemplos de la sección 6 del enunciado. Se deben reportar todos los
# errores del archivo, cada uno con su número de línea.
    addi x1, x2, x3         # Error: addi espera un inmediato
    addi x1, x2, 4096       # Error: inmediato fuera de rango [-2048, 2047]
    addi x1, x2, 0x7FF      # Correcto
    slli x1, x2, 32         # Error: desplazamiento fuera de rango [0, 31]
    beq  x1, x2, nowhere    # Error: etiqueta 'nowhere' no definida
