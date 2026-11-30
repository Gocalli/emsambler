# Líneas mal formadas.
    sw   x1, 12(x2          # falta el paréntesis de cierre
1abc: nop                   # una etiqueta no puede empezar con un dígito
    lw   x1, 4(x2)(x3)      # acceso a memoria mal escrito
