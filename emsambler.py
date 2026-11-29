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

INSTRUCCIONES_B = {
    "beq": {"funct3": 0b000},  # Salta si rs1 == rs2
    "bne": {"funct3": 0b001},  # Salta si rs1 != rs2
    "blt": {"funct3": 0b100},  # Salta si rs1 < rs2
    "bge": {"funct3": 0b101},  # Salta si rs1 >= rs2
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

def limpiar_linea(linea):
    """Elimina comentarios (#) y espacios sobrantes."""
    if "#" in linea:
        linea = linea.split("#")[0]  # Se queda solo con lo que está antes del '#'
    return linea.strip()

def mapear_etiquetas(lineas_codigo):
    """Mapea etiquetas a direcciones de memoria (PC)."""
    etiquetas = {}
    instrucciones_limpias = []
    pc = 0
    for linea in lineas_codigo:
        linea = limpiar_linea(linea)
        if not linea:
            continue  # Salta líneas vacías

        if ":" in linea:
            partes_etiqueta = linea.split(":", 1)
            nombre_etiqueta = partes_etiqueta[0].strip()
            etiquetas[nombre_etiqueta] = pc  # Guardamos la dirección actual
            linea = partes_etiqueta[1].strip()  # Lo que quede después de ':'

        if linea:
            instrucciones_limpias.append((pc, linea))  # Tupla (dirección, texto)
            pc += 4  # Cada instrucción RISC-V avanza 4 bytes

    return etiquetas, instrucciones_limpias

def traducir_instruccion(etiquetas, instrucciones_limpias):
    """Función placeholder para traducir una instrucción a binario.
    Esta función se implementará en la función principal ensamblar_programa."""
    resultado = []
    for pc_actual, linea in instrucciones_limpias:
        partes = linea.replace(",", " ").split()
        mnemonico = partes[0].lower()

        if mnemonico in INSTRUCCIONES_R:
            rd  = obtener_numero_registro(partes[1])
            rs1 = obtener_numero_registro(partes[2])
            rs2 = obtener_numero_registro(partes[3])
            cod = (
                (INSTRUCCIONES_R[mnemonico]["funct7"] << 25) |
                (rs2 << 20) | (rs1 << 15) |
                (INSTRUCCIONES_R[mnemonico]["funct3"] << 12) |
                (rd << 7) | 0b0110011
            )
        elif mnemonico in INSTRUCCIONES_I:
            rd  = obtener_numero_registro(partes[1])
            rs1 = obtener_numero_registro(partes[2])
            imm = int(partes[3]) & 0xFFF
            cod = (
                (imm << 20) | (rs1 << 15) |
                (INSTRUCCIONES_I[mnemonico]["funct3"] << 12) |
                (rd << 7) | 0b0010011
            )
        elif mnemonico in INSTRUCCIONES_B:
            rs1 = obtener_numero_registro(partes[1])
            rs2 = obtener_numero_registro(partes[2])
            destino = partes[3]

            # Calculamos el salto en bytes
            if destino in etiquetas:
                offset = etiquetas[destino] - pc_actual
            else:
                offset = int(destino)  # Por si escribieron un número directo

            # Desarmamos el offset en los 4 pedazos del Formato Tipo B
            imm_12   = (offset >> 12) & 0x1
            imm_10_5 = (offset >> 5)  & 0x3F
            imm_4_1  = (offset >> 1)  & 0xF
            imm_11   = (offset >> 11) & 0x1

            cod = (
                (imm_12   << 31) |
                (imm_10_5 << 25) |
                (rs2      << 20) |
                (rs1      << 15) |
                (INSTRUCCIONES_B[mnemonico]["funct3"] << 12) |
                (imm_4_1  << 8)  |
                (imm_11   << 7)  |
                0b1100011
            )
        resultado.append((pc_actual, linea, cod))
        return resultado

def ensamblar_programa(lineas_codigo):
    """Convierte un programa en ensamblador RISC-V a código binario de 32 bits."""
    # --- PRIMERA PASADA: Mapear etiquetas ---
    etiquetas, instrucciones_limpias = mapear_etiquetas(lineas_codigo)
    
    # --- SEGUNDA PASADA: Traducir cada instrucción a 32 bits ---
    resultado = traducir_instruccion(etiquetas, instrucciones_limpias)

    return etiquetas, resultado

# --- PRUEBA DE UN BUCLE REAL EN RISC-V ---
programa = [
    "addi x1, x0, 3      # Contador = 3",
    "bucle:",
    "addi x1, x1, -1     # Resta 1 al contador",
    "bne  x1, x0, bucle  # Si x1 != 0, vuelve a 'bucle' (salto hacia atrás: -4 bytes)",
    "add  x2, x1, x0     # Fin del programa"
]

tabla_etiquetas, binario_final = ensamblar_programa(programa)

print("Tabla de símbolos (Etiquetas):", tabla_etiquetas)
print("-" * 65)
for pc, inst, cod in binario_final:
    print(f"0x{pc:02x} | {inst:<22} | 0x{cod:08x}")