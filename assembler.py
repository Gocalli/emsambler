import sys
import os
import re
             
# --- TABLAS DE DEFINICIÓN ---
INSTRUCCIONES_R = {
    "add": {"funct3": 0b000, "funct7": 0b0000000},
    "sub": {"funct3": 0b000, "funct7": 0b0100000},
    "sll": {"funct3": 0b001, "funct7": 0b0000000},
    "slt": {"funct3": 0b010, "funct7": 0b0000000},
    "sltu": {"funct3": 0b011, "funct7": 0b0000000},
    "xor": {"funct3": 0b100, "funct7": 0b0000000},
    "srl": {"funct3": 0b101, "funct7": 0b0000000},
    "sra": {"funct3": 0b101, "funct7": 0b0100000},
    "or":  {"funct3": 0b110, "funct7": 0b0000000},
    "and": {"funct3": 0b111, "funct7": 0b0000000},
}

INSTRUCCIONES_I = {
    "addi": {"funct3": 0b000},
    "slti": {"funct3": 0b010},
    "sltiu": {"funct3": 0b011},
    "xori": {"funct3": 0b100},
    "ori":  {"funct3": 0b110},
    "andi": {"funct3": 0b111},
}

# TIPO I - Desplazamientos / Shifts (opcode = 0b0010011)
INSTRUCCIONES_I_SHIFT = {
    "slli": {"funct3": 0b001, "funct7": 0b0000000},
    "srli": {"funct3": 0b101, "funct7": 0b0000000},
    "srai": {"funct3": 0b101, "funct7": 0b0100000},
}

# TIPO I - Carga de Memoria / Loads (opcode = 0b0000011)
INSTRUCCIONES_LOAD = {
    "lb":  {"funct3": 0b000},
    "lh":  {"funct3": 0b001},
    "lw":  {"funct3": 0b010},
    "lbu": {"funct3": 0b100},
    "lhu": {"funct3": 0b101},
}

# TIPO S - Guardado en Memoria / Stores (opcode = 0b0100011)
INSTRUCCIONES_S = {
    "sb": {"funct3": 0b000},
    "sh": {"funct3": 0b001},
    "sw": {"funct3": 0b010},
}

INSTRUCCIONES_B = {
    "beq": {"funct3": 0b000},
    "bne": {"funct3": 0b001},
    "blt": {"funct3": 0b100},
    "bge": {"funct3": 0b101},
    "bltu": {"funct3": 0b110},
    "bgeu": {"funct3": 0b111},
}

INSTRUCCIONES_U = {
    "lui":   {"opcode": 0b0110111},
    "auipc": {"opcode": 0b0010111},
}

INSTRUCCIONES_J = {
    "jal": {"opcode": 0b1101111},
}
# TIPO I - Salto indirecto por registro (opcode = 0b1100111)
INSTRUCCIONES_JALR = {
    "jalr": {"funct3": 0b000},
}

# TIPO I - Llamadas al sistema (opcode = 0b1110011, sin operandos)
INSTRUCCIONES_SISTEMA = {
    "ecall":  {"imm": 0b000000000000},
    "ebreak": {"imm": 0b000000000001},
}

# Tabla de nombres ABI estándar de RISC-V
ALIAS_REGISTROS = {
    "zero": 0,
    "ra": 1,  "sp": 2,  "gp": 3,  "tp": 4,
    "t0": 5,  "t1": 6,  "t2": 7,
    "s0": 8,  "fp": 8,  "s1": 9,
    "a0": 10, "a1": 11, "a2": 12, "a3": 13,
    "a4": 14, "a5": 15, "a6": 16, "a7": 17,
    "s2": 18, "s3": 19, "s4": 20, "s5": 21,
    "s6": 22, "s7": 23, "s8": 24, "s9": 25,
    "s10": 26, "s11": 27,
    "t3": 28, "t4": 29, "t5": 30, "t6": 31,
}

# Cantidad de operandos que espera cada pseudo-instrucción. Las formas
# cortas de jal/jalr y las cargas/almacenamientos con símbolo no están
# aquí porque comparten nombre con una instrucción base.
OPERANDOS_PSEUDO = {
    "nop": 0, "ret": 0,
    "j": 1, "jr": 1, "call": 1, "tail": 1,
    "mv": 2, "not": 2, "neg": 2, "li": 2, "la": 2,
    "seqz": 2, "snez": 2, "sltz": 2, "sgtz": 2,
    "beqz": 2, "bnez": 2, "blez": 2, "bgez": 2, "bltz": 2, "bgtz": 2,
    "bgt": 3, "ble": 3, "bgtu": 3, "bleu": 3,
}

# Dirección donde empieza cada segmento
INICIO_TEXTO = 0x00000000
INICIO_DATOS = 0x10000000

# Directivas que reservan números en el segmento de datos:
# cuántos bytes ocupa cada valor y qué rango de valores acepta
DIRECTIVAS_DE_DATOS = {
    ".word": {"bytes": 4, "minimo": -0x80000000, "maximo": 0xFFFFFFFF},
    ".half": {"bytes": 2, "minimo": -0x8000,     "maximo": 0xFFFF},
    ".byte": {"bytes": 1, "minimo": -0x80,       "maximo": 0xFF},
}

# --- MANEJO DE ERRORES ---
class ErrorEnsamblado(Exception):
    """
    Agrupa todos los errores encontrados al ensamblar un programa.

    Attributes:
        errores: Lista de tuplas (número de línea, descripción).
    """
    def __init__(self, errores: list):
        super().__init__(f"{len(errores)} error(es) de ensamblado")
        self.errores = errores

def registrar_error(errores: list, num_linea: int, mensaje: str) -> None:
    """
    Añade un error a la lista, sin repetirlo si ya estaba.

    Una pseudo-instrucción de dos instrucciones puede producir el mismo
    error dos veces en la misma línea; solo se reporta una.

    Args:
        errores: Lista donde se acumulan los errores.
        num_linea: Número de línea del archivo fuente.
        mensaje: Descripción del problema.
    """
    if (num_linea, mensaje) not in errores:
        errores.append((num_linea, mensaje))

def verificar_operandos(mnemonico: str, partes: list, cantidad: int) -> None:
    """
    Comprueba que una instrucción tenga la cantidad correcta de operandos.

    Args:
        mnemonico: Nombre de la instrucción.
        partes: Partes separadas de la instrucción (incluye el mnemónico).
        cantidad: Número de operandos que espera la instrucción.

    Raises:
        ValueError: Si sobran o faltan operandos.
    """
    recibidos = len(partes) - 1
    if recibidos != cantidad:
        raise ValueError(f"{mnemonico} espera {cantidad} operando(s) y recibió {recibidos}")

# --- FUNCIONES AUXILIARES DE PARSEO ---
def obtener_numero_registro(reg_str: str) -> int:
    """
    Convierte un registro escrito como texto a su número entero.

    Args:
        reg_str: Registro en formato "x0" a "x31".

    Returns:
        Número entero del registro.

    Raises:
        ValueError: Si el registro no empieza con "x" o está fuera de rango.
    """
    reg_str = reg_str.strip().lower()
    
    if reg_str in ALIAS_REGISTROS:
        return ALIAS_REGISTROS[reg_str]
    # Solo se acepta "x" seguido de dígitos: x0 a x31
    if not re.fullmatch(r"x[0-9]+", reg_str) or int(reg_str[1:]) > 31:
        raise ValueError(f"registro inexistente '{reg_str}'")
    return int(reg_str[1:])

def limpiar_linea(linea: str) -> str:
    """
    Elimina comentarios y espacios de una línea de ensamblador.

    Args:
        linea: Línea original del programa.

    Returns:
        Línea limpia sin comentario ni espacios al inicio o al final.
    """
    
    # El comentario empieza en el primer "#" que esté fuera de comillas,
    # para no cortar una cadena como .string "a # b"
    dentro_de_comillas = False
    for posicion, caracter in enumerate(linea):
        if caracter == '"':
            dentro_de_comillas = not dentro_de_comillas
        elif caracter == "#" and not dentro_de_comillas:
            linea = linea[:posicion]
            break
    return linea.strip()

def parsear_memoria(operando_mem: str) -> tuple[int, int]:
    """
    Convierte '8(x2)' o '-4(x10)' en una tupla (offset, rs1) -> (8, 2) o (-4, 10).
    
    Args:
        operando_mem: Cadena en formato 'offset(rs1)'.
    
    Returns:
        Tupla (offset, rs1) donde offset es un entero y rs1 es el número del registro.
    """
    # Debe tener la forma texto(texto), con ambos paréntesis
    coincidencia = re.fullmatch(r"([^()]*)\(([^()]+)\)", operando_mem)

    if coincidencia is None:
        raise ValueError(f"se esperaba desplazamiento(registro) y se encontró '{operando_mem}'")

    texto_offset, texto_registro = coincidencia.groups()

    # Si se omite el desplazamiento, como en "(sp)", se asume 0
    if texto_offset == "":
        offset = 0
    else:
        offset = parsear_inmediato(texto_offset, -2048, 2047, "desplazamiento")
    rs1 = obtener_numero_registro(texto_registro)
    return offset, rs1

def parsear_inmediato(texto: str, minimo: int, maximo: int, nombre: str = "inmediato") -> int:
    """
    Convierte un inmediato escrito como texto a entero y valida su rango.

    Acepta decimal (-12, 42), hexadecimal (0xFF) y binario (0b1010).

    Args:
        texto: Inmediato tal como aparece en el programa.
        minimo: Menor valor permitido.
        maximo: Mayor valor permitido.
        nombre: Cómo llamar al valor en el mensaje de error.

    Returns:
        Valor entero del inmediato.

    Raises:
        ValueError: Si el texto no es un número o está fuera de rango.
    """
    try:
        valor = int(texto, 0)
    except ValueError:
        raise ValueError(f"se esperaba un {nombre} y se encontró '{texto}'") from None

    if valor < minimo or valor > maximo:
        raise ValueError(f"{nombre} {valor} fuera de rango [{minimo}, {maximo}]")
    return valor

def calcular_salto(destino: str, etiquetas: dict, pc_actual: int, minimo: int, maximo: int) -> int:
    """
    Calcula el desplazamiento de un salto o bifurcación y valida su alcance.

    Args:
        destino: Etiqueta de destino, o un desplazamiento numérico.
        etiquetas: Direcciones asociadas a cada etiqueta.
        pc_actual: Dirección de memoria de la instrucción que salta.
        minimo: Menor desplazamiento que cabe en el formato.
        maximo: Mayor desplazamiento que cabe en el formato.

    Returns:
        Desplazamiento relativo al PC de la instrucción.

    Raises:
        ValueError: Si la etiqueta no existe, el destino está demasiado
            lejos o el desplazamiento es impar.
    """
    if destino in etiquetas:
        offset = etiquetas[destino] - pc_actual
    else:
        try:
            offset = int(destino, 0)
        except ValueError:
            raise ValueError(f"etiqueta '{destino}' no definida") from None

    if offset < minimo or offset > maximo:
        raise ValueError(f"destino del salto fuera de alcance: desplazamiento {offset} fuera de rango [{minimo}, {maximo}]")
    if offset % 2 != 0:
        raise ValueError(f"el desplazamiento del salto debe ser par: {offset}")
    return offset

# --- CODIFICADORES POR FORMATO ---

# 1. FORMATO TIPO R (Operaciones entre registros: add, sub, xor, or, and)
#  31       25 24   20 19   15 14    12 11    7 6        0
# +-----------+-------+-------+--------+-------+----------+
# |  funct7   |  rs2  |  rs1  | funct3 |  rd   |  opcode  |
# +-----------+-------+-------+--------+-------+----------+
#    7 bits    5 bits  5 bits   3 bits  5 bits    7 bits   (opcode = 0110011)
def codificar_tipo_r(mnemonico: str, partes: list) -> int:
    """
    Codifica una instrucción de tipo R.

    Args:
        mnemonico: Nombre de la instrucción, por ejemplo "add".
        partes: Partes separadas de la instrucción.

    Returns:
        Entero de 32 bits con la instrucción codificada.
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
def codificar_tipo_i(mnemonico: str, partes: list) -> int:
    """
    Codifica una instrucción de tipo I.

    Args:
        mnemonico: Nombre de la instrucción, por ejemplo "addi".
        partes: Partes separadas de la instrucción.

    Returns:
        Entero de 32 bits con la instrucción codificada.
    """
    rd  = obtener_numero_registro(partes[1])
    rs1 = obtener_numero_registro(partes[2])
    imm = parsear_inmediato(partes[3], -2048, 2047) & 0xFFF
    return (
        (imm << 20) |
        (rs1 << 15) |
        (INSTRUCCIONES_I[mnemonico]["funct3"] << 12) |
        (rd << 7) |
        0b0010011
    )

# 2.1 FORMATO TIPO I (Desplazamientos / Shifts: slli, srli, srai)
# 31       25 24   20 19   15 14    12 11    7 6        0
#+-----------+-------+-------+--------+-------+----------+
#|  funct7   | shamt |  rs1  | funct3 |  rd   |  opcode  |
#+----------+-------+-------+--------+-------+-----------+
#  7 bits    5 bits  5 bits   3 bits  5 bits    7 bits   (opcode = 0010011)
def codificar_tipo_i_shift(mnemonico: str, partes: list) -> int:
    """
    Codifica una instrucción de tipo I para desplazamientos.

    Args:
        mnemonico: Nombre de la instrucción, por ejemplo "slli".
        partes: Partes separadas de la instrucción.

    Returns:
        Entero de 32 bits con la instrucción codificada.
    """
    rd    = obtener_numero_registro(partes[1])
    rs1   = obtener_numero_registro(partes[2])
    # El desplazamiento debe estar entre 0 y 31 (5 bits)
    shamt = parsear_inmediato(partes[3], 0, 31, "desplazamiento")

    return (
        (INSTRUCCIONES_I_SHIFT[mnemonico]["funct7"] << 25) |
        (shamt << 20) |
        (rs1   << 15) |
        (INSTRUCCIONES_I_SHIFT[mnemonico]["funct3"] << 12) |
        (rd    << 7)  |
        0b0010011
    )

# 2.2 FORMATO TIPO I (Cargas de memoria: lw, lh, lb)
#31                 20 19   15 14    12 11    7 6        0
#+---------------------+-------+--------+-------+----------+
#|     offset[11:0]    |  rs1  | funct3 |  rd   |  opcode  |  <-- codificar_load
#+---------------------+-------+--------+-------+----------+
def codificar_load(mnemonico: str, partes: list) -> int:
    """
    Codifica una instrucción de carga de memoria (tipo I).
    
    Args:
        mnemonico: Nombre de la instrucción, por ejemplo "lw".
        partes: Partes separadas de la instrucción.
        
    Returns:
        Entero de 32 bits con la instrucción codificada.
    """
    # Sintaxis: lw rd, offset(rs1)
    rd = obtener_numero_registro(partes[1])
    # parsear_memoria ya valida que el offset quepa en 12 bits
    offset, rs1 = parsear_memoria(partes[2])

    imm = offset & 0xFFF
    return (
        (imm << 20) |
        (rs1 << 15) |
        (INSTRUCCIONES_LOAD[mnemonico]["funct3"] << 12) |
        (rd  << 7)  |
        0b0000011
    )

#2.3 FORMATO TIPO S (Almacenamiento en memoria: sw, sh, sb)
#31       25 24   20 19   15 14    12 11       7 6        0
#+-----------+-------+-------+--------+----------+----------+
#| imm[11:5] |  rs2  |  rs1  | funct3 | imm[4:0] |  opcode  |  <-- codificar_tipo_s
#+-----------+-------+--------+-------+----------+----------+
def codificar_tipo_s(mnemonico: str, partes: list) -> int:
    """
    Codifica una instrucción de tipo S (almacenamiento en memoria).

    Args:
        mnemonico: Nombre de la instrucción, por ejemplo "sw".
        partes: Partes separadas de la instrucción.

    Returns:
        Entero de 32 bits con la instrucción codificada.
    """
    rs2 = obtener_numero_registro(partes[1])
    # parsear_memoria ya valida que el offset quepa en 12 bits
    offset, rs1 = parsear_memoria(partes[2])

    imm = offset & 0xFFF

    # Partimos los 12 bits en dos bloques:
    imm_11_5 = (imm >> 5) & 0x7F  # 7 bits superiores (0x7F = 1111111)
    imm_4_0  = imm & 0x1F         # 5 bits inferiores (0x1F = 11111)

    return (
        (imm_11_5 << 25) |
        (rs2      << 20) |
        (rs1      << 15) |
        (INSTRUCCIONES_S[mnemonico]["funct3"] << 12) |
        (imm_4_0  << 7)  |
        0b0100011
    )

# 3. FORMATO TIPO B (Saltos condicionales / Branch: beq, bne, blt, bge)
#  31   30       25 24   20 19   15 14    12 11      8   7   6        0
# +----+-----------+-------+-------+--------+---------+-----+----------+
# |imm | imm[10:5] |  rs2  |  rs1  | funct3 |imm[4:1] | imm |  opcode  |
# |[12]|           |       |       |        |         |[11] |          |
# +----+-----------+-------+-------+--------+---------+-----+----------+
#  1bit   6 bits    5 bits  5 bits   3 bits   4 bits   1bit    7 bits   (opcode = 1100011)
def codificar_tipo_b(mnemonico: str, partes: list, etiquetas: dict, pc_actual: int) -> int:
    """
    Codifica una instrucción de tipo B.

    Args:
        mnemonico: Nombre de la instrucción, por ejemplo "beq".
        partes: Partes separadas de la instrucción.
        etiquetas: Direcciones asociadas a cada etiqueta.
        pc_actual: Dirección de memoria de la instrucción.

    Returns:
        Entero de 32 bits con la instrucción codificada.
    """
    rs1 = obtener_numero_registro(partes[1])
    rs2 = obtener_numero_registro(partes[2])
    destino = partes[3]

    # 13 bits con signo; el bit 0 no se almacena
    offset = calcular_salto(destino, etiquetas, pc_actual, -4096, 4094)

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

#31                                 12 11    7 6        0
#+-------------------------------------+-------+----------+
#|              imm[31:12]             |  rd   |  opcode  |
#+-------------------------------------+-------+----------+
#                20 bits                 5 bits    7 bits
def codificar_tipo_u(mnemonico: str, partes: list) -> int:
    """
    Codifica una instrucción de tipo U.

    Args:
        mnemonico: Nombre de la instrucción, por ejemplo "lui".
        partes: Partes separadas de la instrucción.

    Returns:
        Entero de 32 bits con la instrucción codificada.
    """
    # Sintaxis: lui rd, imm20
    rd    = obtener_numero_registro(partes[1])
    # El operando es el valor de los 20 bits superiores (0 a 0xFFFFF)
    imm20 = parsear_inmediato(partes[2], 0, 0xFFFFF)

    return (
        (imm20 << 12) |
        (rd    << 7)  |
        INSTRUCCIONES_U[mnemonico]["opcode"]
    )

#31   30         21   20   19         12 11    7 6        0
#+----+-------------+------+-------------+-------+----------+
#|imm |  imm[10:1]  | imm  |  imm[19:12] |  rd   |  opcode  |
#|[20]|             | [11] |             |       |          |
#+----+-------------+------+-------------+-------+----------+
#1bit    10 bits     1bit     8 bits     5 bits    7 bits   (opcode = 1101111)
def codificar_tipo_j(mnemonico: str, partes: list, etiquetas: dict, pc_actual: int) -> int:
    """
    Codifica una instrucción de tipo J.

    Args:
        mnemonico: Nombre de la instrucción, por ejemplo "jal".
        partes: Partes separadas de la instrucción.
        etiquetas: Direcciones asociadas a cada etiqueta.
        pc_actual: Dirección de memoria de la instrucción.

    Returns:
        Entero de 32 bits con la instrucción codificada.
    """
    # Sintaxis: jal rd, etiqueta
    rd = obtener_numero_registro(partes[1])
    destino = partes[2]

    # 21 bits con signo; el bit 0 no se almacena
    offset = calcular_salto(destino, etiquetas, pc_actual, -1048576, 1048574)

    # Extraemos los 4 bloques del offset usando nuestra regla (>> X) & MASCARA
    imm_20    = (offset >> 20) & 0x1
    imm_10_1  = (offset >> 1)  & 0x3FF
    imm_11    = (offset >> 11) & 0x1
    imm_19_12 = (offset >> 12) & 0xFF

    return (
        (imm_20    << 31) |
        (imm_10_1  << 21) |
        (imm_11    << 20) |
        (imm_19_12 << 12) |
        (rd        << 7)  |
        INSTRUCCIONES_J[mnemonico]["opcode"]
    )

# FORMATO TIPO I - Salto indirecto por registro: jalr
#  31                 20 19   15 14    12 11    7 6        0
# +---------------------+-------+--------+-------+----------+
# |     offset[11:0]    |  rs1  | funct3 |  rd   |  opcode  |
# +---------------------+-------+--------+-------+----------+
#         12 bits        5 bits   3 bits  5 bits    7 bits   (opcode = 1100111, funct3 = 000)
def codificar_jalr(mnemonico: str, partes: list) -> int:
    """
    Codifica una instrucción de tipo I para salto indirecto por registro (jalr).
    
    Args:
        mnemonico: Nombre de la instrucción, por ejemplo "jalr".
        partes: Partes separadas de la instrucción. 
    """
    
    rd = obtener_numero_registro(partes[1])
    offset, rs1 = parsear_memoria(partes[2])
    imm = offset & 0xFFF
    return (
        (imm << 20) |
        (rs1 << 15) |
        (INSTRUCCIONES_JALR[mnemonico]["funct3"] << 12) |
        (rd  << 7)  |
        0b1100111
    )

# FORMATO TIPO I - Llamadas al sistema: ecall, ebreak
#  31                 20 19   15 14    12 11    7 6        0
# +---------------------+-------+--------+-------+----------+
# |      imm[11:0]      | 00000 |  000   | 00000 |  opcode  |
# +---------------------+-------+--------+-------+----------+
#         12 bits        5 bits   3 bits  5 bits    7 bits   (opcode = 1110011)
def codificar_sistema(mnemonico: str, partes: list) -> int:
    """
    Codifica una instrucción de sistema (ecall o ebreak).

    Args:
        mnemonico: Nombre de la instrucción, por ejemplo "ecall".
        partes: Partes separadas de la instrucción.

    Returns:
        Entero de 32 bits con la instrucción codificada.

    Raises:
        ValueError: Si la instrucción recibe operandos.
    """
    if len(partes) != 1:
        raise ValueError(f"{mnemonico} no recibe operandos")

    return (
        (INSTRUCCIONES_SISTEMA[mnemonico]["imm"] << 20) |
        0b1110011
    )

# --- PASADAS DEL ENSAMBLADOR ---
def mapear_etiquetas(lineas_codigo: list, errores: list) -> tuple[dict, list]:
    """
    Mapea las etiquetas a sus direcciones de memoria.

    Args:
        lineas_codigo: Líneas del código ensamblador.
        errores: Lista donde se acumulan los errores encontrados.

    Returns:
        Una tupla con el diccionario de etiquetas y las instrucciones
        limpias, como tuplas (pc, texto, número de línea del archivo).
    """
    etiquetas = {}
    linea_de_etiqueta = {}  # Dónde se definió cada etiqueta, para los mensajes
    instrucciones_limpias = []

    # Cada segmento lleva su propio contador de dirección. Si el programa
    # no tiene directivas, todo queda en el segmento de código.
    segmento = "text"
    pc = INICIO_TEXTO
    direccion_datos = INICIO_DATOS

    for num_linea, linea in enumerate(lineas_codigo, start=1):
        linea = limpiar_linea(linea)
        if not linea:
            continue

        # Solo cuenta como etiqueta un ":" que esté antes de cualquier
        # comilla, para no confundirse con .string "hora: 10"
        if ":" in linea.split('"')[0]:
            partes_etiqueta = linea.split(":", 1)
            nombre_etiqueta = partes_etiqueta[0].strip()
            linea = partes_etiqueta[1].strip()

            if not re.fullmatch(r"[A-Za-z_.$][A-Za-z0-9_.$]*", nombre_etiqueta):
                registrar_error(errores, num_linea, f"nombre de etiqueta inválido '{nombre_etiqueta}'")
            elif nombre_etiqueta in etiquetas:
                registrar_error(
                    errores, num_linea,
                    f"etiqueta '{nombre_etiqueta}' duplicada "
                    f"(ya se definió en la línea {linea_de_etiqueta[nombre_etiqueta]})"
                )
            else:
                # La etiqueta toma la dirección del segmento en el que está
                if segmento == "text":
                    etiquetas[nombre_etiqueta] = pc
                else:
                    etiquetas[nombre_etiqueta] = direccion_datos
                linea_de_etiqueta[nombre_etiqueta] = num_linea

        if not linea:
            continue

        try:
            if linea.startswith("."):
                # Una directiva puede cambiar de segmento o reservar datos
                segmento, bytes_ocupados = procesar_directiva(linea, segmento)
                direccion_datos += bytes_ocupados
                continue

            if segmento == "data":
                raise ValueError("las instrucciones solo se permiten en el segmento .text")

            expandidas = expandir_pseudo_instruccion(linea)
        except ValueError as error:
            registrar_error(errores, num_linea, str(error))
            continue

        for pseudo_linea in expandidas:
            instrucciones_limpias.append((pc, pseudo_linea, num_linea))
            pc += 4

    return etiquetas, instrucciones_limpias

def procesar_directiva(linea: str, segmento: str) -> tuple[str, int]:
    """
    Interpreta una directiva (.text, .data, .word, .half, .byte, .string).

    El contenido de los datos no se guarda: solo hace falta saber cuántos
    bytes ocupa cada directiva para darle su dirección a las etiquetas.

    Args:
        linea: Directiva limpia, sin etiqueta ni comentario.
        segmento: Segmento actual, "text" o "data".

    Returns:
        Tupla con el segmento en el que queda el programa y la cantidad
        de bytes que la directiva ocupa en el segmento de datos.

    Raises:
        ValueError: Si la directiva no existe, está mal formada o aparece
            fuera del segmento de datos.
    """
    # Se separa el nombre de la directiva del resto de la línea
    nombre = linea.split()[0].lower()
    resto = linea[len(nombre):].strip()

    # .text y .data solo cambian de segmento
    if nombre == ".text" or nombre == ".data":
        if resto != "":
            raise ValueError(f"la directiva {nombre} no recibe operandos")
        return nombre[1:], 0

    if nombre not in DIRECTIVAS_DE_DATOS and nombre != ".string":
        raise ValueError(f"directiva desconocida '{nombre}'")

    # Las demás directivas reservan datos
    if segmento != "data":
        raise ValueError(f"la directiva {nombre} solo se permite en el segmento .data")

    if nombre == ".string":
        # Debe ser un único texto entre comillas dobles
        if len(resto) < 2 or not resto.startswith('"') or not resto.endswith('"'):
            raise ValueError('la directiva .string espera un texto entre comillas')
        texto = resto[1:-1]

        # Una secuencia de escape como \n se escribe con dos caracteres
        # pero ocupa un solo byte
        texto = re.sub(r"\\.", "x", texto)

        # Si queda una comilla en medio, había más de un texto
        if '"' in texto:
            raise ValueError('la directiva .string espera un solo texto entre comillas')

        # La cadena termina en un byte 0
        return segmento, len(texto.encode("utf-8")) + 1

    # .word, .half y .byte: uno o más valores separados por comas
    datos = DIRECTIVAS_DE_DATOS[nombre]
    valores = resto.split(",")
    for valor in valores:
        parsear_inmediato(valor.strip(), datos["minimo"], datos["maximo"], "valor")

    return segmento, len(valores) * datos["bytes"]

def expandir_pseudo_instruccion(linea: str) -> list[str]:
    """
    Convierte pseudo-instrucciones en instrucciones reales RV32I.

    Args:
        linea: Instrucción limpia, sin etiqueta ni comentario.

    Returns:
        Lista con una o más instrucciones reales. Si la línea no es una
        pseudo-instrucción, la lista contiene la misma línea.
    """
    partes = linea.replace(",", " ").split()
    if not partes:
        raise ValueError(f"línea mal formada '{linea}'")
    mnemonico = partes[0].lower()

    if mnemonico in OPERANDOS_PSEUDO:
        verificar_operandos(mnemonico, partes, OPERANDOS_PSEUDO[mnemonico])

    if mnemonico == "nop":
        return ["addi x0, x0, 0"]
    elif mnemonico == "mv":
        # mv rd, rs -> addi rd, rs, 0
        return [f"addi {partes[1]}, {partes[2]}, 0"]
    elif mnemonico == "not":
        # not rd, rs -> xori rd, rs, -1
        return [f"xori {partes[1]}, {partes[2]}, -1"]
    elif mnemonico == "neg":
        # neg rd, rs -> sub rd, x0, rs
        return [f"sub {partes[1]}, x0, {partes[2]}"]
    elif mnemonico == "j":
        # j etiqueta -> jal x0, etiqueta
        return [f"jal x0, {partes[1]}"]
    elif mnemonico == "jr":
        # jr rs -> jalr x0, 0(rs)
        return [f"jalr x0, 0({partes[1]})"]
    elif mnemonico == "ret":
        # ret -> jalr x0, 0(ra)
        return ["jalr x0, 0(ra)"]
    # --- Comparaciones con cero ---
    elif mnemonico == "seqz":
        # seqz rd, rs -> sltiu rd, rs, 1
        return [f"sltiu {partes[1]}, {partes[2]}, 1"]
    elif mnemonico == "snez":
        # snez rd, rs -> sltu rd, x0, rs
        return [f"sltu {partes[1]}, x0, {partes[2]}"]
    elif mnemonico == "sltz":
        # sltz rd, rs -> slt rd, rs, x0
        return [f"slt {partes[1]}, {partes[2]}, x0"]
    elif mnemonico == "sgtz":
        # sgtz rd, rs -> slt rd, x0, rs
        return [f"slt {partes[1]}, x0, {partes[2]}"]

    # --- Bifurcaciones contra cero ---
    elif mnemonico == "beqz":
        # beqz rs, L -> beq rs, x0, L
        return [f"beq {partes[1]}, x0, {partes[2]}"]
    elif mnemonico == "bnez":
        # bnez rs, L -> bne rs, x0, L
        return [f"bne {partes[1]}, x0, {partes[2]}"]
    elif mnemonico == "blez":
        # blez rs, L -> bge x0, rs, L
        return [f"bge x0, {partes[1]}, {partes[2]}"]
    elif mnemonico == "bgez":
        # bgez rs, L -> bge rs, x0, L
        return [f"bge {partes[1]}, x0, {partes[2]}"]
    elif mnemonico == "bltz":
        # bltz rs, L -> blt rs, x0, L
        return [f"blt {partes[1]}, x0, {partes[2]}"]
    elif mnemonico == "bgtz":
        # bgtz rs, L -> blt x0, rs, L
        return [f"blt x0, {partes[1]}, {partes[2]}"]

    # --- Bifurcaciones con los operandos invertidos ---
    elif mnemonico == "bgt":
        # bgt rs, rt, L -> blt rt, rs, L
        return [f"blt {partes[2]}, {partes[1]}, {partes[3]}"]
    elif mnemonico == "ble":
        # ble rs, rt, L -> bge rt, rs, L
        return [f"bge {partes[2]}, {partes[1]}, {partes[3]}"]
    elif mnemonico == "bgtu":
        # bgtu rs, rt, L -> bltu rt, rs, L
        return [f"bltu {partes[2]}, {partes[1]}, {partes[3]}"]
    elif mnemonico == "bleu":
        # bleu rs, rt, L -> bgeu rt, rs, L
        return [f"bgeu {partes[2]}, {partes[1]}, {partes[3]}"]

    # --- Formas cortas de jal y jalr (un solo operando) ---
    elif mnemonico == "jal" and len(partes) == 2:
        # jal L -> jal x1, L
        return [f"jal x1, {partes[1]}"]
    elif mnemonico == "jalr" and len(partes) == 2 and "(" not in partes[1]:
        # jalr rs -> jalr x1, 0(rs)
        return [f"jalr x1, 0({partes[1]})"]

    elif mnemonico == "li":
        rd = partes[1]
        valor = parsear_inmediato(partes[2], -0x80000000, 0xFFFFFFFF)

        # El inmediato se interpreta como un valor de 32 bits con signo
        # (por ejemplo, 0xFFFFFFFF equivale a -1)
        if valor > 0x7FFFFFFF:
            valor -= 0x100000000

        # Caso 1: Cabe en 12 bits con signo (-2048 a 2047) -> 1 sola instrucción
        if -2048 <= valor <= 2047:
            return [f"addi {rd}, x0, {valor}"]

        alta, baja = separar_alta_baja(valor)

        # Caso 2: La parte baja es 0 -> basta con lui
        if baja == 0:
            return [f"lui {rd}, {alta}"]

        # Caso 3: Número de 32 bits -> 2 instrucciones (lui + addi)
        return [
            f"lui {rd}, {alta}",
            f"addi {rd}, {rd}, {baja}"
        ]

    # --- Pseudo-instrucciones con símbolo (siempre 2 instrucciones) ---
    # La dirección del símbolo aún no se conoce en esta pasada, así que se
    # dejan los marcadores %hi(S) y %lo(S); resolver_simbolos los reemplaza
    # por su valor en la segunda pasada.
    elif mnemonico == "la":
        # la rd, S -> auipc rd, hi ; addi rd, rd, lo
        rd, simbolo = partes[1], partes[2]
        return [
            f"auipc {rd}, %hi({simbolo})",
            f"addi {rd}, {rd}, %lo({simbolo})"
        ]
    elif mnemonico == "call":
        # call L -> auipc x1, hi ; jalr x1, lo(x1)
        return [
            f"auipc x1, %hi({partes[1]})",
            f"jalr x1, %lo({partes[1]})(x1)"
        ]
    elif mnemonico == "tail":
        # tail L -> auipc x6, hi ; jalr x0, lo(x6)
        return [
            f"auipc x6, %hi({partes[1]})",
            f"jalr x0, %lo({partes[1]})(x6)"
        ]
    elif mnemonico in INSTRUCCIONES_LOAD and len(partes) == 3 and es_simbolo(partes[2]):
        # lw rd, S -> auipc rd, hi ; lw rd, lo(rd)
        rd, simbolo = partes[1], partes[2]
        return [
            f"auipc {rd}, %hi({simbolo})",
            f"{mnemonico} {rd}, %lo({simbolo})({rd})"
        ]
    elif mnemonico in INSTRUCCIONES_S and len(partes) == 4:
        # sw rs, S, rt -> auipc rt, hi ; sw rs, lo(rt)
        rs, simbolo, rt = partes[1], partes[2], partes[3]
        return [
            f"auipc {rt}, %hi({simbolo})",
            f"{mnemonico} {rs}, %lo({simbolo})({rt})"
        ]

    return [linea]

def separar_alta_baja(valor: int) -> tuple[int, int]:
    """
    Separa un valor en los 20 bits superiores y los 12 inferiores.

    La instrucción que suma la parte baja extiende su signo, así que se
    suma 0x800 al calcular la parte alta para compensar cuando el bit 11
    de la parte baja es 1.

    Args:
        valor: Valor de 32 bits con signo.

    Returns:
        Tupla (alta, baja): alta como campo de 20 bits sin signo y baja
        en el rango -2048 a 2047.
    """
    alta = (valor + 0x800) >> 12
    baja = valor - (alta << 12)
    return alta & 0xFFFFF, baja

def es_simbolo(operando: str) -> bool:
    """
    Indica si un operando es un símbolo y no un acceso a memoria o un número.

    Args:
        operando: Texto del operando, por ejemplo "dato", "8(sp)" o "12".

    Returns:
        True si el operando es el nombre de una etiqueta.
    """
    if "(" in operando:
        return False
    try:
        int(operando, 0)
        return False
    except ValueError:
        return True

def resolver_simbolos(linea: str, etiquetas: dict, pc_actual: int) -> str:
    """
    Reemplaza los marcadores %hi(S) y %lo(S) por su valor numérico.

    El valor es la distancia entre el símbolo y la instrucción auipc. El
    marcador %hi va en el propio auipc; %lo va en la instrucción siguiente,
    por eso su auipc está 4 bytes antes.

    Args:
        linea: Instrucción ya expandida.
        etiquetas: Direcciones asociadas a cada etiqueta.
        pc_actual: Dirección de memoria de la instrucción.

    Returns:
        La instrucción con los marcadores reemplazados.

    Raises:
        ValueError: Si el símbolo no está definido.
    """
    def reemplazar(coincidencia: re.Match) -> str:
        parte, simbolo = coincidencia.group(1), coincidencia.group(2)
        if simbolo not in etiquetas:
            raise ValueError(f"etiqueta '{simbolo}' no definida")

        pc_auipc = pc_actual if parte == "hi" else pc_actual - 4
        alta, baja = separar_alta_baja(etiquetas[simbolo] - pc_auipc)
        return str(alta if parte == "hi" else baja)

    return re.sub(r"%(hi|lo)\(([^)]+)\)", reemplazar, linea)

def codificar_instruccion(linea: str, etiquetas: dict, pc_actual: int) -> tuple[str, int]:
    """
    Codifica una instrucción real ya expandida.

    Args:
        linea: Texto de la instrucción.
        etiquetas: Direcciones asociadas a cada etiqueta.
        pc_actual: Dirección de memoria de la instrucción.

    Returns:
        Tupla con el texto final de la instrucción y su codificación.

    Raises:
        ValueError: Si la instrucción no existe o sus operandos son incorrectos.
    """
    # Falta resolver los símbolos de la, call, tail y cargas/almacenamientos
    linea = resolver_simbolos(linea, etiquetas, pc_actual)
    partes = linea.replace(",", " ").split()
    mnemonico = partes[0].lower()

    if mnemonico in INSTRUCCIONES_R:
        verificar_operandos(mnemonico, partes, 3)
        cod = codificar_tipo_r(mnemonico, partes)
    elif mnemonico in INSTRUCCIONES_I:
        verificar_operandos(mnemonico, partes, 3)
        cod = codificar_tipo_i(mnemonico, partes)
    elif mnemonico in INSTRUCCIONES_I_SHIFT:
        verificar_operandos(mnemonico, partes, 3)
        cod = codificar_tipo_i_shift(mnemonico, partes)
    elif mnemonico in INSTRUCCIONES_LOAD:
        verificar_operandos(mnemonico, partes, 2)
        cod = codificar_load(mnemonico, partes)
    elif mnemonico in INSTRUCCIONES_S:
        verificar_operandos(mnemonico, partes, 2)
        cod = codificar_tipo_s(mnemonico, partes)
    elif mnemonico in INSTRUCCIONES_B:
        verificar_operandos(mnemonico, partes, 3)
        cod = codificar_tipo_b(mnemonico, partes, etiquetas, pc_actual)
    elif mnemonico in INSTRUCCIONES_U:
        verificar_operandos(mnemonico, partes, 2)
        cod = codificar_tipo_u(mnemonico, partes)
    elif mnemonico in INSTRUCCIONES_J:
        verificar_operandos(mnemonico, partes, 2)
        cod = codificar_tipo_j(mnemonico, partes, etiquetas, pc_actual)
    elif mnemonico in INSTRUCCIONES_JALR:
        verificar_operandos(mnemonico, partes, 2)
        cod = codificar_jalr(mnemonico, partes)
    elif mnemonico in INSTRUCCIONES_SISTEMA:
        verificar_operandos(mnemonico, partes, 0)
        cod = codificar_sistema(mnemonico, partes)
    else:
        raise ValueError(f"instrucción desconocida '{mnemonico}'")

    return linea, cod

def traducir_instrucciones(etiquetas: dict, instrucciones_limpias: list, errores: list) -> list:
    """
    Traduce las instrucciones limpias a su representación binaria.

    Args:
        etiquetas: Direcciones asociadas a cada etiqueta.
        instrucciones_limpias: Tuplas con contador de programa, texto y
            número de línea del archivo.
        errores: Lista donde se acumulan los errores encontrados.

    Returns:
        Lista de tuplas con contador de programa, instrucción y codificación.
    """
    resultado = []
    for pc_actual, linea, num_linea in instrucciones_limpias:
        # Si una instrucción falla se anota el error y se sigue con las
        # demás, para reportar todos los errores del archivo
        try:
            linea, cod = codificar_instruccion(linea, etiquetas, pc_actual)
        except ValueError as error:
            registrar_error(errores, num_linea, str(error))
            continue

        resultado.append((pc_actual, linea, cod))

    return resultado

def ensamblar_programa(lineas_codigo: list) -> tuple[dict, list]:
    """
    Ensambla un programa dado en formato de lista de cadenas.

    Args:
        lineas_codigo: Líneas del código ensamblador.

    Returns:
        Una tupla con la tabla de etiquetas y las instrucciones traducidas.

    Raises:
        ErrorEnsamblado: Si el programa tiene al menos un error. Contiene
            todos los errores encontrados, ordenados por línea.
    """
    errores = []
    etiquetas, instrucciones_limpias = mapear_etiquetas(lineas_codigo, errores)
    resultado = traducir_instrucciones(etiquetas, instrucciones_limpias, errores)

    if errores:
        raise ErrorEnsamblado(sorted(errores))
    return etiquetas, resultado


def leer_archivo_asm(ruta_entrada):
    """Lee un archivo .asm y devuelve una lista con todas sus líneas."""
    with open(ruta_entrada, "r", encoding="utf-8") as archivo:
        return archivo.readlines()
    
def guardar_archivo_hex(binario_final, ruta_hex):
    """Exporta las instrucciones ensambladas a un archivo .hex (8 dígitos por línea)."""
    with open(ruta_hex, "w", encoding="utf-8") as f_hex:
        for pc, inst, cod in binario_final:
            f_hex.write(f"{cod:08x}\n")
def main():
    # Verificamos que el usuario pase al menos el archivo .asm
    if len(sys.argv) < 2:
        print("Uso correcto: python assembler.py <entrada.asm> [salida.hex]", file=sys.stderr)
        sys.exit(1)

    archivo_asm = sys.argv[1]

    # Si pasó un segundo argumento, lo usamos; si no, generamos <nombre>.hex automáticamente
    if len(sys.argv) >= 3:
        archivo_hex = sys.argv[2]
    else:
        nombre_base = os.path.splitext(archivo_asm)[0]
        archivo_hex = f"{nombre_base}.hex"

    try:
        lineas = leer_archivo_asm(archivo_asm)
        etiquetas, binario_final = ensamblar_programa(lineas)
        guardar_archivo_hex(binario_final, archivo_hex)

        print(f"Ensamblado exitoso: '{archivo_asm}' -> '{archivo_hex}'")
        print("Etiquetas encontradas:", etiquetas)
        print("-" * 65)
        for pc, inst, cod in binario_final:
            print(f"0x{pc:04x} | {inst:<25} | 0x{cod:08x}")

    except OSError as error:
        # No se pudo leer la entrada o escribir la salida
        print(f"{error.filename}: error: {error.strerror}", file=sys.stderr)
        sys.exit(1)
    except ErrorEnsamblado as error:
        # Un mensaje por error, con el formato archivo:línea: error: descripción.
        # No se genera el archivo de salida y se termina con código distinto de 0.
        for num_linea, mensaje in error.errores:
            print(f"{archivo_asm}:{num_linea}: error: {mensaje}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()


           