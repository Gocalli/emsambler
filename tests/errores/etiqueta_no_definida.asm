# Se usan etiquetas que no aparecen en el programa.
inicio:
    beq x1, x2, nowhere
    j   perdido
    la  t0, dato            # dos instrucciones, pero un solo mensaje
    j   inicio              # correcta
