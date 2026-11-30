# Ejemplo de la sección 4.1 del enunciado: suma 10 + 9 + ... + 1 en a1.
# Se omite la directiva .text del original porque las directivas todavía
# no están implementadas; sin directivas se asume .text.
main:   li   a0, 10         # contador
        li   a1, 0          # acumulador
loop:   beqz a0, end
        add  a1, a1, a0
        addi a0, a0, -1
        j    loop
end:    j    end
