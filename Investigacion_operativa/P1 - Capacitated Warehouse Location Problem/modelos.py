"""Modelos en Gurobi del problema de ubicación de depósitos con capacidad.

Sirven para cualquier instancia que cargue lector_instancias.leer_instancia:
conjuntos IV a XIII (cap41, ..., cap134) y A, B, C (capa, capb, capc, eligiendo
la capacidad).

formulacion_entera (cant_ij = unidades enviadas de i a j)
    Versión "debil":
        min  sum_i F_i open_i + sum_i sum_j (C_ij / D_j) cant_ij
        s.a. sum_i cant_ij = D_j                 para todo j   (demanda)
             sum_j cant_ij <= Q_i open_i         para todo i   (capacidad)
             cant_ij entera >= 0, open_i binaria
    Versión "fuerte": la anterior más
             cant_ij <= D_j open_i               para todo i, j

formulacion_real (x_ij = proporción de la demanda de j que sale de i)
    Versión "fraccionaria":
        min  sum_i F_i open_i + sum_i sum_j C_ij x_ij
        s.a. x_ij >= 0                           para todo i, j
             sum_j D_j x_ij <= Q_i open_i        para todo i   (capacidad)
             sum_i x_ij = 1                      para todo j   (demanda)
             x_ij real, open_i binaria
    Versión "unica": la anterior con x_ij binaria (sin la no negatividad explícita).

Ejemplo:
    from lector_instancias import leer_instancia
    from modelos import formulacion_entera, formulacion_real

    inst = leer_instancia("instancias/capa.txt", 8000)
    modelo, res = formulacion_entera(inst, version="fuerte", tiempo_limite=600)
    modelo, res = formulacion_real(inst, version="unica", tiempo_limite=600)
"""

from __future__ import annotations

import time

import gurobipy as gp
from gurobipy import GRB

from lector_instancias import Instancia, leer_instancia

VERSIONES_ENTERA = ("debil", "fuerte")
VERSIONES_PROPORCIONES = ("fraccionaria", "unica")


def _entorno_silencioso() -> gp.Env:
    """Entorno de Gurobi que no imprime el encabezado de la licencia."""
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.start()
    return env


_LINEAS_LICENCIA = ("license", "WLS", "LicenseID")


def _imprimir_log(modelo: gp.Model, donde: int) -> None:
    """Imprime el log de Gurobi salteando las líneas con datos de la licencia."""
    if donde == GRB.Callback.MESSAGE:
        linea = modelo.cbGet(GRB.Callback.MSG_STRING)
        if not any(p.lower() in linea.lower() for p in _LINEAS_LICENCIA):
            print(linea, end="")


def _nuevo_modelo(nombre: str, verbose: bool) -> gp.Model:
    modelo = gp.Model(nombre, env=_entorno_silencioso())
    modelo.Params.OutputFlag = 1 if verbose else 0
    return modelo


def _resolver(
    modelo: gp.Model,
    t0: float,
    tiempo_limite: float | None,
    verbose: bool,
) -> float:
    """Fija el límite de tiempo, optimiza y devuelve el tiempo de construcción."""
    modelo.update()
    t_construccion = time.perf_counter() - t0

    if tiempo_limite is not None:
        modelo.Params.TimeLimit = max(0.0, tiempo_limite - t_construccion)

    if verbose:
        # El log se imprime desde el callback para no mostrar las líneas de la licencia.
        modelo.Params.LogToConsole = 0
        modelo.optimize(_imprimir_log)
    else:
        modelo.optimize()
    return t_construccion


def _resultado_base(
    modelo: gp.Model,
    inst: Instancia,
    version: str,
    open_: gp.tupledict,
    t_construccion: float,
) -> dict:
    hay_solucion = modelo.SolCount > 0
    return {
        "instancia": inst.nombre,
        "version": version,
        "estado": modelo.Status,
        "objetivo": modelo.ObjVal if hay_solucion else None,
        "cota": modelo.ObjBound,
        "gap": modelo.MIPGap if hay_solucion else None,
        "tiempo_construccion": t_construccion,
        "tiempo_resolucion": modelo.Runtime,
        "nodos": int(modelo.NodeCount),
        "abiertos": [i + 1 for i in range(inst.m) if open_[i].X > 0.5] if hay_solucion else [],
    }


def formulacion_entera(
    inst: Instancia,
    version: str = "debil",
    tiempo_limite: float | None = None,
    verbose: bool = True,
) -> tuple[gp.Model, dict]:
    """Construye y resuelve el modelo con cantidades enteras cant_ij para `inst`.

    Parámetros:
        inst: instancia leída con leer_instancia.
        version: "debil" o "fuerte".
        tiempo_limite: segundos totales para construir y resolver (el TimeLimit de
            Gurobi es este valor menos el tiempo de construcción). None = sin límite.
        verbose: si es True, se muestra el log de la optimización.

    Devuelve el modelo y un diccionario con estado, objetivo, cota, gap, tiempos,
    nodos explorados del branch-and-bound, depósitos abiertos (numerados desde 1)
    y cantidades distintas de cero (si hay solución).
    """
    if version not in VERSIONES_ENTERA:
        raise ValueError(f"version tiene que ser una de {VERSIONES_ENTERA} (se pasó {version!r}).")

    t0 = time.perf_counter()
    I = range(inst.m)
    J = range(inst.n)

    modelo = _nuevo_modelo(f"CWLP_{inst.nombre}_{version}", verbose)

    cant = modelo.addVars(I, J, vtype=GRB.INTEGER, lb=0, name="cant")
    open_ = modelo.addVars(I, vtype=GRB.BINARY, name="open")

    modelo.setObjective(
        gp.quicksum(inst.F[i] * open_[i] for i in I)
        + gp.quicksum((inst.C[i][j] / inst.D[j]) * cant[i, j] for i in I for j in J),
        GRB.MINIMIZE,
    )

    modelo.addConstrs((cant.sum("*", j) == inst.D[j] for j in J), name="demanda")
    modelo.addConstrs((cant.sum(i, "*") <= inst.Q[i] * open_[i] for i in I), name="capacidad")

    if version == "fuerte":
        modelo.addConstrs(
            (cant[i, j] <= inst.D[j] * open_[i] for i in I for j in J), name="apertura"
        )

    t_construccion = _resolver(modelo, t0, tiempo_limite, verbose)

    resultado = _resultado_base(modelo, inst, version, open_, t_construccion)
    resultado["cantidades"] = (
        {(i, j): round(cant[i, j].X) for i in I for j in J if cant[i, j].X > 0.5}
        if modelo.SolCount > 0
        else None
    )
    return modelo, resultado


def formulacion_real(
    inst: Instancia,
    version: str = "fraccionaria",
    tiempo_limite: float | None = None,
    verbose: bool = True,
) -> tuple[gp.Model, dict]:
    """Construye y resuelve el modelo con proporciones x_ij para `inst`.

    Parámetros:
        inst: instancia leída con leer_instancia.
        version: "fraccionaria" (x_ij real >= 0) o "unica" (x_ij binaria).
        tiempo_limite: segundos totales para construir y resolver (el TimeLimit de
            Gurobi es este valor menos el tiempo de construcción). None = sin límite.
        verbose: si es True, se muestra el log de la optimización.

    Devuelve el modelo y un diccionario con estado, objetivo, cota, gap, tiempos,
    nodos explorados del branch-and-bound, depósitos abiertos (numerados desde 1)
    y proporciones x_ij distintas de cero (si hay solución).
    """
    if version not in VERSIONES_PROPORCIONES:
        raise ValueError(
            f"version tiene que ser una de {VERSIONES_PROPORCIONES} (se pasó {version!r})."
        )

    t0 = time.perf_counter()
    I = range(inst.m)
    J = range(inst.n)

    modelo = _nuevo_modelo(f"CWLP_{inst.nombre}_{version}", verbose)

    if version == "fraccionaria":
        x = modelo.addVars(I, J, vtype=GRB.CONTINUOUS, lb=0, name="x")
    else:
        x = modelo.addVars(I, J, vtype=GRB.BINARY, name="x")
    open_ = modelo.addVars(I, vtype=GRB.BINARY, name="open")

    modelo.setObjective(
        gp.quicksum(inst.F[i] * open_[i] for i in I)
        + gp.quicksum(inst.C[i][j] * x[i, j] for i in I for j in J),
        GRB.MINIMIZE,
    )

    modelo.addConstrs(
        (gp.quicksum(inst.D[j] * x[i, j] for j in J) <= inst.Q[i] * open_[i] for i in I),
        name="capacidad",
    )
    modelo.addConstrs((x.sum("*", j) == 1 for j in J), name="demanda")

    t_construccion = _resolver(modelo, t0, tiempo_limite, verbose)

    resultado = _resultado_base(modelo, inst, version, open_, t_construccion)
    resultado["proporciones"] = (
        {(i, j): x[i, j].X for i in I for j in J if x[i, j].X > 1e-9}
        if modelo.SolCount > 0
        else None
    )
    return modelo, resultado


if __name__ == "__main__":
    import sys

    versiones = VERSIONES_ENTERA + VERSIONES_PROPORCIONES
    if len(sys.argv) < 2:
        print(f"Uso: py -3.13 modelos.py <ruta> [{'|'.join(versiones)}] [capacidad|-] [tiempo_limite]")
        print("     py -3.13 modelos.py instancias/cap41.txt fuerte")
        print("     py -3.13 modelos.py instancias/capa.txt unica 8000 600")
        sys.exit(1)
    ruta = sys.argv[1]
    version = sys.argv[2] if len(sys.argv) > 2 else "debil"
    cap = float(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] != "-" else None
    limite = float(sys.argv[4]) if len(sys.argv) > 4 else None

    if version not in versiones:
        print(f"version tiene que ser una de {versiones} (se pasó {version!r}).")
        sys.exit(1)
    funcion = formulacion_entera if version in VERSIONES_ENTERA else formulacion_real

    _, r = funcion(leer_instancia(ruta, cap), version, limite, verbose=False)
    print(f"{r['instancia']} ({r['version']}): estado {r['estado']}")
    print(f"  construcción {r['tiempo_construccion']:.2f} s, resolución {r['tiempo_resolucion']:.2f} s, "
          f"nodos {r['nodos']}")
    if r["objetivo"] is not None:
        print(f"  objetivo {r['objetivo']:.3f}, cota {r['cota']:.3f}, gap {100 * r['gap']:.4f} %")
        print(f"  abiertos {r['abiertos']}")
