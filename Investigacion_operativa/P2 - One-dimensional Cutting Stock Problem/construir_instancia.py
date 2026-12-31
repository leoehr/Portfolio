"""Construcción de instancias del One-dimensional Cutting Stock Problem a partir de BPPLIB.

Fuente: BPPLIB (Delorme, Iori y Martello), https://github.com/mdelorme2/BPPLIB
Se leen los archivos en formato CSP (por ejemplo, los de 3_Wäscher_CSP.rar).
Las cotas y el estado de cada instancia se toman de Solutions.xlsx de BPPLIB
(Instances/Solutions/), que por defecto se busca en la misma carpeta que este archivo.

Formato de cada archivo:

    m                       cantidad de tipos de pieza
    W                       ancho de la bobina madre
    w_1 b_1                 ancho y demanda de cada tipo de pieza (m líneas)
    ...
    w_m b_m

El archivo se lee como una secuencia de números separados por espacios o
tabulaciones, sin depender de los saltos de línea.

Notación (la del enunciado):
    W      ancho de las bobinas madre
    m      cantidad de tipos de pieza
    w[i]   ancho de la pieza de tipo i
    b[i]   cantidad de piezas de tipo i pedidas
    LB     mejor cota inferior publicada (columna "Best LB" de Solutions.xlsx)
    UB     mejor cota superior publicada (columna "Best UB" de Solutions.xlsx)
    estado "Solved" u "Open" (columna "Status" de Solutions.xlsx)
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import openpyxl

SOLUCIONES_POR_DEFECTO = Path(__file__).resolve().parent / "Solutions.xlsx"


@dataclass(frozen=True)
class Instancia:
    nombre: str
    W: int
    m: int
    w: list[int]
    b: list[int]
    LB: int
    UB: int
    estado: str


@lru_cache(maxsize=None)
def leer_soluciones(ruta: Path) -> dict[str, tuple[int, int, str]]:
    """Lee Solutions.xlsx (todas las hojas) y devuelve {nombre: (LB, UB, estado)}."""
    libro = openpyxl.load_workbook(ruta, read_only=True, data_only=True)
    soluciones: dict[str, tuple[int, int, str]] = {}
    for hoja in libro.worksheets:
        filas = hoja.iter_rows(values_only=True)
        encabezado = next(filas)
        if tuple(encabezado[:4]) != ("Name", "Best LB", "Best UB", "Status"):
            raise ValueError(f"{ruta.name}, hoja {hoja.title!r}: encabezado inesperado {encabezado}.")
        for fila in filas:
            nombre, lb, ub, estado = fila[:4]
            if nombre is None:
                continue
            if estado not in ("Solved", "Open"):
                raise ValueError(
                    f"{ruta.name}: la instancia {nombre} tiene estado {estado!r}. "
                    "Si es None, abrí y guardá el archivo en Excel para que calcule la fórmula."
                )
            soluciones[str(nombre).strip()] = (int(lb), int(ub), estado)
    libro.close()
    return soluciones


def construir_instancia(ruta: str | Path, soluciones: str | Path = SOLUCIONES_POR_DEFECTO) -> Instancia:
    """Lee un archivo de BPPLIB en formato CSP y devuelve la instancia, con LB, UB y estado."""
    ruta = Path(ruta)
    tokens = ruta.read_text().split()
    pos = 0

    def siguiente() -> int:
        nonlocal pos
        if pos >= len(tokens):
            raise ValueError(f"{ruta.name}: el archivo terminó antes de lo esperado.")
        token = tokens[pos]
        pos += 1
        return int(token)

    m = siguiente()
    W = siguiente()

    w: list[int] = []
    b: list[int] = []
    for _ in range(m):
        w.append(siguiente())
        b.append(siguiente())

    if pos != len(tokens):
        raise ValueError(f"{ruta.name}: sobran {len(tokens) - pos} valores al final del archivo.")

    for i in range(m):
        if w[i] > W:
            raise ValueError(f"{ruta.name}: la pieza {i} tiene ancho {w[i]}, mayor que W = {W}.")

    tabla = leer_soluciones(Path(soluciones).resolve())
    clave = ruta.name if ruta.name in tabla else ruta.stem
    if clave not in tabla:
        raise ValueError(f"{ruta.name}: la instancia no aparece en {Path(soluciones).name}.")
    LB, UB, estado = tabla[clave]

    return Instancia(nombre=ruta.stem, W=W, m=m, w=w, b=b, LB=LB, UB=UB, estado=estado)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python construir_instancia.py ruta/a/instancia.txt")
        sys.exit(1)
    inst = construir_instancia(sys.argv[1])
    print(f"{inst.nombre}: {inst.m} tipos de pieza, W = {inst.W}")
    print(f"LB = {inst.LB}   UB = {inst.UB}   estado: {inst.estado}")
    print(f"Piezas pedidas: {sum(inst.b)}   Ancho total pedido: {sum(wi * bi for wi, bi in zip(inst.w, inst.b))}")
