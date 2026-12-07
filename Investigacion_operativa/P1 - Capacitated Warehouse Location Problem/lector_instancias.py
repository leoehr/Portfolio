"""Lector de instancias de OR-Library para el problema de ubicación de depósitos con capacidad.

Fuente: https://www.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html
Se usan los conjuntos IV a XIII (archivos cap41.txt a cap134.txt).

Formato de cada archivo:

    m n
    Q_1 F_1                 capacidad y costo fijo de cada depósito (m líneas)
    ...
    Q_m F_m
    D_1                     demanda del cliente 1
    C_11 C_21 ... C_m1      costo de mandar TODA la demanda del cliente 1 desde cada depósito
    ...
    D_n
    C_1n ... C_mn

Los costos de cada cliente pueden ocupar varias líneas, así que el archivo se lee
como una secuencia de números separados por espacios, sin depender de los saltos
de línea.

Notación (la del enunciado):
    m      cantidad de depósitos candidatos
    n      cantidad de clientes
    Q[i]   capacidad del depósito i
    F[i]   costo fijo de abrir el depósito i
    D[j]   demanda del cliente j
    C[i][j] costo de atender toda la demanda del cliente j desde el depósito i
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Instancia:
    nombre: str
    m: int
    n: int
    Q: list[float]
    F: list[float]
    D: list[float]
    C: list[list[float]]  # C[i][j], con i depósito y j cliente


def leer_instancia(ruta: str | Path) -> Instancia:
    """Lee un archivo capXX.txt de OR-Library y devuelve la instancia."""
    ruta = Path(ruta)
    tokens = ruta.read_text().split()
    pos = 0

    def siguiente() -> str:
        nonlocal pos
        if pos >= len(tokens):
            raise ValueError(f"{ruta.name}: el archivo terminó antes de lo esperado.")
        token = tokens[pos]
        pos += 1
        return token

    m = int(siguiente())
    n = int(siguiente())

    Q: list[float] = []
    F: list[float] = []
    for _ in range(m):
        capacidad = siguiente()
        if capacidad.lower() == "capacity":
            raise ValueError(
                f"{ruta.name}: la capacidad no es numérica. Es una instancia de los "
                "conjuntos A, B o C, que este lector no contempla."
            )
        Q.append(float(capacidad))
        F.append(float(siguiente()))

    D: list[float] = []
    C: list[list[float]] = [[0.0] * n for _ in range(m)]
    for j in range(n):
        D.append(float(siguiente()))
        for i in range(m):
            C[i][j] = float(siguiente())

    if pos != len(tokens):
        raise ValueError(f"{ruta.name}: sobran {len(tokens) - pos} valores al final del archivo.")

    return Instancia(nombre=ruta.stem, m=m, n=n, Q=Q, F=F, D=D, C=C)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python lector_instancias.py ruta/a/cap41.txt")
        sys.exit(1)
    inst = leer_instancia(sys.argv[1])
    print(f"{inst.nombre}: {inst.m} depósitos, {inst.n} clientes")
    print(f"Capacidad total: {sum(inst.Q):.0f}   Demanda total: {sum(inst.D):.0f}")
