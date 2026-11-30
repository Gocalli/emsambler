main:
    addi a0, zero, 7
    jal  ra, duplicar     # Llama a la función 'duplicar'
    mv   s0, a0           # Guarda el resultado en s0
    j    fin              # Salta al final

duplicar:
    add  a0, a0, a0       # Duplica a0
    ret                   # Regresa a 'main' usando ra

fin:
    nop