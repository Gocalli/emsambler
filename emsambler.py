# 1. Tabla de definición para instrucciones Tipo R
# Todas comparten el mismo opcode: 0b0110011 (51 en decimal)
INSTRUCCIONES_R = {
    "add": {"funct3": 0b000, "funct7": 0b0000000},
    "sub": {"funct3": 0b000, "funct7": 0b0100000},
    "xor": {"funct3": 0b100, "funct7": 0b0000000},
    "or":  {"funct3": 0b110, "funct7": 0b0000000},
    "and": {"funct3": 0b111, "funct7": 0b0000000},
}

INSTRUCCIONES_I = {
    "addi": {"funct3": 0b000},
    "xori": {"funct3": 0b100},
    "ori":  {"funct3": 0b110},
    "andi": {"funct3": 0b111},
}

def obtener_numero_registro(reg_str):
    """Convierte 'x1' -> 1, 'x31' -> 31. Valida que sea un registro válido."""
    reg_str = reg_str.strip().lower()
    if not reg_str.startswith("x"):
        raise ValueError(f"Registro inválido: {reg_str}")
    
    num = int(reg_str[1:])  # Toma todo después de la 'x' y lo vuelve entero
    if num < 0 or num > 31:
        raise ValueError(f"Registro fuera de rango (0-31): {reg_str}")
    return num

def ensamblar_linea(linea):
    """Toma una línea de texto en ensamblador y devuelve su entero de 32 bits."""
    # Limpiamos espacios extra y reemplazamos comas por espacios para separar fácil
    # Ej: "add x1, x2, x3" -> "add x1  x2  x3" -> ['add', 'x1', 'x2', 'x3']
    partes = linea.replace(",", " ").split()
    
    if not partes:
        return None  # Si la línea está vacía, la ignoramos

    mnemonico = partes[0].lower()

    if mnemonico in INSTRUCCIONES_R:
        # Extraemos los operandos en el orden de ensamblador: op rd, rs1, rs2
        rd  = obtener_numero_registro(partes[1])
        rs1 = obtener_numero_registro(partes[2])
        rs2 = obtener_numero_registro(partes[3])

        # Buscamos los códigos fijos en nuestro diccionario
        opcode = 0b0110011
        funct3 = INSTRUCCIONES_R[mnemonico]["funct3"]
        funct7 = INSTRUCCIONES_R[mnemonico]["funct7"]

        # Empaquetamos los 32 bits
        instruccion = (
            (funct7 << 25) |
            (rs2    << 20) |
            (rs1    << 15) |
            (funct3 << 12) |
            (rd     << 7)  |
            opcode
        )
    # CASO 2: Instrucciones Tipo I (ej. addi x1, x2, -5)
    elif mnemonico in INSTRUCCIONES_I:
        rd  = obtener_numero_registro(partes[1])
        rs1 = obtener_numero_registro(partes[2])
        imm = int(partes[3])  # Convertimos el texto '-5' o '10' a entero

        # Validamos que el número quepa en 12 bits con signo (-2048 a 2047)
        if imm < -2048 or imm > 2047:
            raise ValueError(f"Inmediato fuera de rango (-2048 a 2047): {imm}")

        opcode = 0b0010011
        funct3 = INSTRUCCIONES_I[mnemonico]["funct3"]
        
        # Aplicamos máscara de 12 bits (0xFFF) para manejar negativos correctamente
        imm_12bits = imm & 0xFFF

        return (
            (imm_12bits << 20) |
            (rs1        << 15) |
            (funct3     << 12) |
            (rd         << 7)  |
            opcode
        )

    else:
        raise ValueError(f"Instrucción desconocida: {mnemonico}")
    
    return instruccion  

# --- PRUEBA DEL ENSAMBLADOR ---
codigo_ejemplo = [
    "add x1, x2, x3",
    "sub x5, x6, x7",
    "and x10, x11, x12",
    "or  x0, x1, x2"
]

print(f"{'INSTRUCCIÓN':<20} | {'HEXADECIMAL':<12} | {'BINARIO (32 BITS)'}")
print("-" * 72)

for linea in codigo_ejemplo:
    cod_maquina = ensamblar_linea(linea)
    print(f"{linea:<20} | 0x{cod_maquina:08x}   | {cod_maquina:032b}")