# --- TABLAS DE DEFINICIÓN ---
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
    "beq": {"funct3": 0b000},
    "bne": {"funct3": 0b001},
    "blt": {"funct3": 0b100},
    "bge": {"funct3": 0b101},
}

# --- FUNCIONES AUXILIARES DE PARSEO ---
def obtener_numero_registro(reg_str):
    reg_str = reg_str.strip().lower()
    if not reg_str.startswith("x"):
        raise ValueError(f"Registro inválido: {reg_str}")
    num = int(reg_str[1:])
    if num < 0 or num > 31:
        raise ValueError(f"Registro fuera de rango (0-31): {reg_str}")
    return num

def limpiar_linea(linea):
    if "#" in linea:
        linea = linea.split("#")[0]
    return linea.strip()

# --- CODIFICADORES POR FORMATO ---
def codificar_tipo_r(mnemonico, partes):
    rd  = obtener_numero_registro(partes[1])
    rs1 = obtener_numero_registro(partes[2])
    rs2 = obtener_numero_registro(partes[3])
    return (
        (INSTRUCCIONES_R[mnemonico]["funct7"] << 25) |
        (rs2 << 20) |
        (rs1 << 15) |
        (INSTRUCCIONES_R[mnemonico]["funct3"] << 12) |
        (rd << 7) |
        0b0110011
    )

def codificar_tipo_i(mnemonico, partes):
    rd  = obtener_numero_registro(partes[1])
    rs1 = obtener_numero_registro(partes[2])
    imm = int(partes[3]) & 0xFFF
    return (
        (imm << 20) |
        (rs1 << 15) |
        (INSTRUCCIONES_I[mnemonico]["funct3"] << 12) |
        (rd << 7) |
        0b0010011
    )

def codificar_tipo_b(mnemonico, partes, etiquetas, pc_actual):
    rs1 = obtener_numero_registro(partes[1])
    rs2 = obtener_numero_registro(partes[2])
    destino = partes[3]

    offset = etiquetas[destino] - pc_actual if destino in etiquetas else int(destino)

    imm_12   = (offset >> 12) & 0x1
    imm_10_5 = (offset >> 5)  & 0x3F
    imm_4_1  = (offset >> 1)  & 0xF
    imm_11   = (offset >> 11) & 0x1

    return (
        (imm_12   << 31) |
        (imm_10_5 << 25) |
        (rs2      << 20) |
        (rs1      << 15) |
        (INSTRUCCIONES_B[mnemonico]["funct3"] << 12) |
        (imm_4_1  << 8)  |
        (imm_11   << 7)  |
        0b1100011
    )

# --- PASADAS DEL ENSAMBLADOR ---
def mapear_etiquetas(lineas_codigo):
    etiquetas = {}
    instrucciones_limpias = []
    pc = 0
    for linea in lineas_codigo:
        linea = limpiar_linea(linea)
        if not linea:
            continue

        if ":" in linea:
            partes_etiqueta = linea.split(":", 1)
            nombre_etiqueta = partes_etiqueta[0].strip()
            etiquetas[nombre_etiqueta] = pc
            linea = partes_etiqueta[1].strip()

        if linea:
            instrucciones_limpias.append((pc, linea))
            pc += 4

    return etiquetas, instrucciones_limpias

def traducir_instrucciones(etiquetas, instrucciones_limpias):
    resultado = []
    for pc_actual, linea in instrucciones_limpias:
        partes = linea.replace(",", " ").split()
        mnemonico = partes[0].lower()

        if mnemonico in INSTRUCCIONES_R:
            cod = codificar_tipo_r(mnemonico, partes)
        elif mnemonico in INSTRUCCIONES_I:
            cod = codificar_tipo_i(mnemonico, partes)
        elif mnemonico in INSTRUCCIONES_B:
            cod = codificar_tipo_b(mnemonico, partes, etiquetas, pc_actual)
        else:
            raise ValueError(f"Instrucción desconocida en 0x{pc_actual:02x}: {mnemonico}")

        resultado.append((pc_actual, linea, cod))

    return resultado 

def ensamblar_programa(lineas_codigo):
    etiquetas, instrucciones_limpias = mapear_etiquetas(lineas_codigo)
    resultado = traducir_instrucciones(etiquetas, instrucciones_limpias)
    return etiquetas, resultado

# --- PRUEBA ---
programa = [
    "addi x1, x0, 3      # Contador = 3",
    "bucle:",
    "addi x1, x1, -1     # Resta 1 al contador",
    "bne  x1, x0, bucle  # Si x1 != 0, vuelve a 'bucle'",
    "add  x2, x1, x0     # Fin del programa"
]

tabla_etiquetas, binario_final = ensamblar_programa(programa)

print("Tabla de símbolos (Etiquetas):", tabla_etiquetas)
print("-" * 65)
for pc, inst, cod in binario_final:
    print(f"0x{pc:02x} | {inst:<22} | 0x{cod:08x}")