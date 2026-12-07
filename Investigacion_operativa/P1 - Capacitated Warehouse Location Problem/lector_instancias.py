"""Lector de instancias de OR-Library para el problema de ubicación de depósitos con capacidad.

Fuente: https://www.brunel.ac.uk/~mastjjb/jeb/orlib/capinfo.html
Se usan los conjuntos IV a XIII (archivos cap41.txt a cap134.txt) y A, B y C
(archivos capa.txt, capb.txt y capc.txt).

En capa, capb y capc la capacidad de cada depósito aparece como la palabra
"capacity": cada archivo representa cuatro problemas que solo difieren en esa
capacidad, que es la misma para todos los depósitos. Para leerlos hay que elegir
la capacidad con el argumento `capacidad` de `leer_instancia`. Los valores con
óptimo publicado (archivo capopt de OR-Library) están en CAPACIDADES_PUBLICADAS.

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
import warnings
from dataclasses import dataclass
from pathlib import Path

# Capacidades con óptimo publicado en capopt.txt de OR-Library, de menor a mayor.
CAPACIDADES_PUBLICADAS: dict[str, list[float]] = {
    "capa": [8000, 10000, 12000, 14000],
    "capb": [5000, 6000, 7000, 8000],
    "capc": [5000, 5750, 6500, 7250],
}


@dataclass(frozen=True)
class Instancia:
    nombre: str
    m: int
    n: int
    Q: list[float]
    F: list[float]
    D: list[float]
    C: list[list[float]]  # C[i][j], con i depósito y j cliente


def leer_instancia(ruta: str | Path, capacidad: float | None = None) -> Instancia:
    """Lee un archivo de OR-Library y devuelve la instancia.

    `capacidad` solo se usa (y es obligatoria) en los archivos que traen la palabra
    "capacity" en lugar de la capacidad (capa, capb y capc): se asigna a todos los
    depósitos. En los archivos con capacidades numéricas tiene que quedar en None.
    """
    ruta = Path(ruta)
    publicadas = CAPACIDADES_PUBLICADAS.get(ruta.stem, [])
    if capacidad is not None and capacidad <= 0:
        raise ValueError(f"{ruta.name}: la capacidad tiene que ser positiva (se pasó {capacidad}).")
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
    capacidad_variable = False
    for i in range(m):
        token = siguiente()
        es_variable = token.lower() == "capacity"
        if i == 0:
            capacidad_variable = es_variable
        elif es_variable != capacidad_variable:
            raise ValueError(f"{ruta.name}: el depósito {i + 1} mezcla capacidades numéricas y 'capacity'.")

        if es_variable:
            if capacidad is None:
                sugeridas = ", ".join(f"{q:g}" for q in publicadas) or "ninguna"
                raise ValueError(
                    f"{ruta.name}: el archivo no trae la capacidad de los depósitos; "
                    f"hay que elegirla con el argumento `capacidad`. "
                    f"Valores con óptimo publicado: {sugeridas}."
                )
            Q.append(float(capacidad))
        else:
            if capacidad is not None:
                raise ValueError(
                    f"{ruta.name}: el archivo ya trae capacidades numéricas; "
                    f"no se puede elegir otra (se pasó capacidad={capacidad})."
                )
            Q.append(float(token))
        F.append(float(siguiente()))

    if capacidad_variable and float(capacidad) not in publicadas:
        warnings.warn(
            f"{ruta.name}: no hay óptimo publicado para capacidad={capacidad:g}. "
            f"Valores publicados: {', '.join(f'{q:g}' for q in publicadas) or 'ninguno'}.",
            stacklevel=2,
        )

    D: list[float] = []
    C: list[list[float]] = [[0.0] * n for _ in range(m)]
    for j in range(n):
        D.append(float(siguiente()))
        for i in range(m):
            C[i][j] = float(siguiente())

    if pos != len(tokens):
        raise ValueError(f"{ruta.name}: sobran {len(tokens) - pos} valores al final del archivo.")

    nombre = f"{ruta.stem}-{float(capacidad):g}" if capacidad_variable else ruta.stem
    return Instancia(nombre=nombre, m=m, n=n, Q=Q, F=F, D=D, C=C)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        print("Uso: python lector_instancias.py ruta/a/cap41.txt")
        print("     python lector_instancias.py ruta/a/capa.txt 8000")
        sys.exit(1)
    cap = float(sys.argv[2]) if len(sys.argv) == 3 else None
    inst = leer_instancia(sys.argv[1], cap)
    print(f"{inst.nombre}: {inst.m} depósitos, {inst.n} clientes")
    print(f"Capacidad total: {sum(inst.Q):.0f}   Demanda total: {sum(inst.D):.0f}")
