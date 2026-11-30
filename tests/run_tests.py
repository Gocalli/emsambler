"""
Ejecuta todas las pruebas del ensamblador.

Uso, desde la raíz del repositorio:

    python tests/run_tests.py

Hay dos tipos de prueba:

- tests/*.asm: programas correctos. Su salida debe ser igual al archivo
  .hex del mismo nombre y el ensamblador debe terminar con código 0.
- tests/errores/*.asm: programas con errores. Los mensajes deben ser
  iguales al archivo .err del mismo nombre, el ensamblador debe terminar
  con código distinto de 0 y no debe generar el archivo de salida.
"""
import glob
import os
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ejecutar(ruta_asm: str, ruta_hex: str) -> subprocess.CompletedProcess:
    """Ejecuta el ensamblador sobre un archivo y devuelve el proceso terminado."""
    return subprocess.run(
        [sys.executable, "assembler.py", ruta_asm, ruta_hex],
        capture_output=True, text=True, encoding="utf-8",
    )


def leer(ruta: str) -> list[str]:
    """Lee un archivo como lista de líneas, sin espacios al final."""
    with open(ruta, "r", encoding="utf-8") as archivo:
        return [linea.rstrip() for linea in archivo.read().splitlines()]


def probar_correcto(ruta_asm: str, ruta_salida: str) -> str:
    """Devuelve una cadena vacía si la prueba pasa, o el motivo del fallo."""
    proceso = ejecutar(ruta_asm, ruta_salida)
    if proceso.returncode != 0:
        return f"terminó con código {proceso.returncode}: {proceso.stderr.strip()}"

    esperado = leer(ruta_asm[:-4] + ".hex")
    obtenido = leer(ruta_salida)
    if obtenido != esperado:
        for numero, (linea_obt, linea_esp) in enumerate(zip(obtenido, esperado), start=1):
            if linea_obt != linea_esp:
                return f"línea {numero} del .hex: se obtuvo {linea_obt} y se esperaba {linea_esp}"
        return f"se obtuvieron {len(obtenido)} líneas y se esperaban {len(esperado)}"
    return ""


def probar_error(ruta_asm: str, ruta_salida: str) -> str:
    """Devuelve una cadena vacía si la prueba pasa, o el motivo del fallo."""
    proceso = ejecutar(ruta_asm, ruta_salida)
    if proceso.returncode == 0:
        return "terminó con código 0 y se esperaba un error"
    if os.path.exists(ruta_salida):
        return "generó el archivo de salida a pesar del error"

    esperado = leer(ruta_asm[:-4] + ".err")
    obtenido = [linea.rstrip() for linea in proceso.stderr.splitlines()]
    if obtenido != esperado:
        return "los mensajes no coinciden:\n      obtenido: " + "\n                ".join(obtenido) + \
               "\n      esperado: " + "\n                ".join(esperado)
    return ""


def main() -> None:
    # Las rutas se pasan relativas a la raíz y con "/", porque el nombre
    # del archivo forma parte de los mensajes de error esperados
    os.chdir(RAIZ)
    pruebas = [(ruta.replace(os.sep, "/"), probar_correcto) for ruta in sorted(glob.glob("tests/*.asm"))]
    pruebas += [(ruta.replace(os.sep, "/"), probar_error) for ruta in sorted(glob.glob("tests/errores/*.asm"))]

    fallos = 0
    with tempfile.TemporaryDirectory() as carpeta_temporal:
        ruta_salida = os.path.join(carpeta_temporal, "salida.hex")
        for ruta_asm, probar in pruebas:
            if os.path.exists(ruta_salida):
                os.remove(ruta_salida)

            motivo = probar(ruta_asm, ruta_salida)
            if motivo:
                fallos += 1
                print(f"FALLÓ  {ruta_asm}\n    {motivo}")
            else:
                print(f"OK     {ruta_asm}")

    print(f"\n{len(pruebas) - fallos} de {len(pruebas)} pruebas pasaron")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
