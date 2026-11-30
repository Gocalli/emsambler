# Ensamblador RV32I

Ensamblador escrito en Python 3 que traduce un programa en lenguaje
ensamblador RISC-V (RV32I) a un archivo hexadecimal, con una instrucción de
32 bits por línea, listo para cargarse con `$readmemh`.

## Uso

```
python assembler.py programa.asm programa.hex
```

- `programa.asm`: archivo de entrada.
- `programa.hex`: archivo de salida. Cada línea tiene 8 dígitos
  hexadecimales, sin prefijo `0x`.

No tiene dependencias: solo usa la biblioteca estándar de Python.

Si el programa tiene errores, se muestran todos con el formato
`archivo:línea: error: descripción`, no se genera el archivo de salida y el
programa termina con código 1.

## Diseño

Todo el código está en `assembler.py`, organizado en cuatro partes:

- **Tablas de instrucciones.** Hay un diccionario por formato (R, I, S, B, U,
  J y sus variantes). Cada uno asocia el mnemónico con los campos fijos de su
  codificación (`funct3`, `funct7` u `opcode`). Otra tabla traduce los nombres
  ABI de los registros (`sp`, `a0`, ...) a su número.
- **Funciones de parseo.** Convierten el texto de un operando en un número:
  registros, inmediatos (decimal, hexadecimal o binario, con validación de
  rango) y accesos a memoria de la forma `desplazamiento(registro)`.
- **Codificadores.** Hay una función por formato. Cada una recibe los
  operandos, ubica cada campo en su posición con desplazamientos de bits y
  devuelve la instrucción como un entero de 32 bits.
- **Pasadas.** El ensamblado se hace en dos pasadas, descritas abajo.

### Resolución de etiquetas

Una instrucción puede saltar a una etiqueta que aparece más adelante, así que
no se puede codificar en una sola lectura. Por eso hay dos pasadas:

1. **Primera pasada (`mapear_etiquetas`).** Recorre el archivo, quita los
   comentarios, expande las pseudoinstrucciones y asigna una dirección a cada
   instrucción (de 4 en 4 desde `0x00000000`). Cuando encuentra una etiqueta,
   guarda la dirección que le corresponde. Las pseudoinstrucciones se
   expanden aquí porque algunas ocupan dos instrucciones y eso cambia las
   direcciones de todo lo que viene después.
2. **Segunda pasada (`traducir_instrucciones`).** Con todas las direcciones
   ya conocidas, codifica cada instrucción. En saltos y bifurcaciones el
   desplazamiento es la dirección de la etiqueta menos la dirección de la
   instrucción que salta.

Las pseudoinstrucciones que usan un símbolo (`la`, `call`, `tail` y las cargas
y almacenamientos con símbolo) se expanden en la primera pasada con unos
marcadores, `%hi(S)` y `%lo(S)`, que la segunda pasada reemplaza por su valor.

### Segmentos y directivas

La primera pasada lleva dos contadores de dirección: uno para el código, que
empieza en `0x00000000`, y otro para los datos, que empieza en `0x10000000`.
Las directivas `.text` y `.data` indican cuál de los dos se está usando, y
una etiqueta toma la dirección del segmento en el que aparece.

Las directivas `.word`, `.half`, `.byte` y `.string` solo avanzan el contador
de datos según los bytes que ocupan. El contenido de los datos no se escribe
en el archivo de salida; solo hace falta su tamaño para calcular las
direcciones de las etiquetas.

## Pseudoinstrucciones de dos instrucciones

### Por qué `li`, `la` y `call` necesitan dos instrucciones

Todas las instrucciones de RV32I miden 32 bits, y en esos 32 bits también
tienen que caber el código de operación y los registros. Por eso una
instrucción como `addi` solo tiene 12 bits para su inmediato, lo que alcanza
para valores entre -2048 y 2047.

Un valor o una dirección de 32 bits no cabe en una sola instrucción, así que
se arma en dos pasos:

- La primera instrucción (`lui` o `auipc`) fija los 20 bits superiores.
- La segunda (`addi` o `jalr`) suma los 12 bits inferiores.

`li` usa `lui` porque carga un valor fijo. `la` y `call` usan `auipc` porque
trabajan con la distancia entre la instrucción actual y el símbolo. Si el
valor de `li` cabe en 12 bits basta con un `addi`, y si sus 12 bits inferiores
son cero basta con un `lui`.

### Por qué se suma `0x800` al calcular la parte alta

La segunda instrucción trata su inmediato de 12 bits como un número con
signo. Si el bit 11 de la parte baja es 1, ese inmediato se interpreta como
negativo y, en lugar de sumar, resta.

Para compensar, la parte alta tiene que ser una unidad mayor en esos casos.
Sumar `0x800` antes de desplazar 12 bits logra justo eso: produce un acarreo
hacia la parte alta solo cuando el bit 11 de la parte baja es 1.

```
hi = (v + 0x800) >> 12
lo = v - (hi << 12)
```

Por ejemplo, para `li t0, 0x12345FFF` la parte baja `0xFFF` se interpreta
como -1. Entonces `hi` es `0x12346` en lugar de `0x12345`, y el resultado es
`0x12346000 - 1 = 0x12345FFF`.

## Pruebas

La carpeta `tests/` contiene programas de prueba y sus salidas esperadas:

- `tests/*.asm` con su `.hex`: `base.asm` cubre las 39 instrucciones base,
  `pseudo.asm` todas las pseudoinstrucciones, `datos.asm` las directivas y
  las etiquetas de datos, y `suma.asm` es el ejemplo del enunciado.
- `tests/errores/*.asm` con su `.err`: un archivo por cada tipo de error,
  con los mensajes que debe producir el ensamblador.

Para ejecutarlas todas, desde la raíz del repositorio:

```
python tests/run_tests.py
```
