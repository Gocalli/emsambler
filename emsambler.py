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
    """
    Convierte un registro en formato de cadena (por ejemplo, "x5") a su número entero correspondiente.
    @param reg_str: Cadena que representa el registro (por ejemplo, "x5").
    @return: Número entero del registro (por ejemplo, 5).
    """
    reg_str = reg_str.strip().lower()
    if not reg_str.startswith("x"):
        raise ValueError(f"Registro inválido: {reg_str}")
    num = int(reg_str[1:])
    if num < 0 or num > 31:
        raise ValueError(f"Registro fuera de rango (0-31): {reg_str}")
    return num

def limpiar_linea(linea):
    """
    Limpia una línea de código ensamblador eliminando comentarios y espacios innecesarios.
    @param linea: Línea de código ensamblador.
    @return: Línea limpia sin comentarios ni espacios al inicio o al final.
    """
    
    if "#" in linea:
        linea = linea.split("#")[0]
    return linea.strip()

# --- CODIFICADORES POR FORMATO ---

# 1. FORMATO TIPO R (Operaciones entre registros: add, sub, xor, or, and)
#  31       25 24   20 19   15 14    12 11    7 6        0
# +-----------+-------+-------+--------+-------+----------+
# |  funct7   |  rs2  |  rs1  | funct3 |  rd   |  opcode  |
# +-----------+-------+-------+--------+-------+----------+
#    7 bits    5 bits  5 bits   3 bits  5 bits    7 bits   (opcode = 0110011)
def codificar_tipo_r(mnemonico, partes):
    """
    Codifica una instrucción de tipo R (registro).
    @param mnemonico: El nombre de la instrucción (por ejemplo, "add").
    @param partes: Lista de partes de la instrucción (por ejemplo, ["add", "x1", "x2", "x3"]).
    @return: Entero de 32 bits que representa la instrucción codificada.
    """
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

# 2. FORMATO TIPO I (Inmediatos y Cargas de memoria: addi, andi, lw)
#  31                 20 19   15 14    12 11    7 6        0
# +---------------------+-------+--------+-------+----------+
# |      imm[11:0]      |  rs1  | funct3 |  rd   |  opcode  |
# +---------------------+-------+--------+-------+----------+
#         12 bits        5 bits   3 bits  5 bits    7 bits   (opcode = 0010011 / 0000011)
def codificar_tipo_i(mnemonico, partes):
    """
    Codifica una instrucción de tipo I (inmediato).
    @param mnemonico: El nombre de la instrucción (por ejemplo, "addi").
    @param partes: Lista de partes de la instrucción (por ejemplo, ["addi", "x1", "x2", "5"]).
    @return: Entero de 32 bits que representa la instrucción codificada.
    """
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

# 3. FORMATO TIPO B (Saltos condicionales / Branch: beq, bne, blt, bge)
#  31   30       25 24   20 19   15 14    12 11      8   7   6        0
# +----+-----------+-------+-------+--------+---------+-----+----------+
# |imm | imm[10:5] |  rs2  |  rs1  | funct3 |imm[4:1] | imm |  opcode  |
# |[12]|           |       |       |        |         |[11] |          |
# +----+-----------+-------+-------+--------+---------+-----+----------+
#  1bit   6 bits    5 bits  5 bits   3 bits   4 bits   1bit    7 bits   (opcode = 1100011)
def codificar_tipo_b(mnemonico: str, partes: list, etiquetas: dict, pc_actual: int) -> int:
    """"
    Codifica una instrucción de tipo B (branch).
    @param mnemonico: El nombre de la instrucción (por ejemplo, "beq").
    @param partes: Lista de partes de la instrucción (por ejemplo, ["beq", "x1", "x2", "label"]).
    @param etiquetas: Diccionario que mapea etiquetas a direcciones de memoria.
    @param pc_actual: La dirección de memoria actual de la instrucción.
    @return: Entero de 32 bits que representa la instrucción codificada.
    """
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
    """
    Mapea las etiquetas a sus direcciones de memoria.
    Devuelve un diccionario de etiquetas y una lista de instrucciones limpias.
    @param lineas_codigo: Lista de líneas de código ensamblador.
    @return: (etiquetas, instrucciones_limpias)"""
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
    """
    Traduce las instrucciones limpias a su representación binaria.
    @param etiquetas: Diccionario que mapea etiquetas a direcciones de memoria.
    @param instrucciones_limpias: Lista de tuplas (pc, linea) de instrucciones
    @return: Lista de tuplas (pc, linea, codificacion) de instrucciones traducidas
    """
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
    """
    Ensambla un programa dado en formato de lista de cadenas.
    Devuelve una tupla con la tabla de etiquetas y la lista de instrucciones traducidas.
    @param lineas_codigo: Lista de líneas de código ensamblador.
    @return: (etiquetas, resultado) donde etiquetas es un diccionario de etiquetas y resultado es una lista de tuplas (pc, linea, codificacion) de instrucciones traducidas
    """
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