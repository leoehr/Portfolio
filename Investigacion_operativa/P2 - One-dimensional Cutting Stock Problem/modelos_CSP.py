"""Modelos en Gurobipy para el One-dimensional Cutting Stock Problem.

Modelo bobina por bobina (diseño propio, basado en las ideas de Kantorovich).

Datos (de una Instancia de construir_instancia.py):
    W      ancho de las bobinas madre
    m      cantidad de tipos de pieza, i = 1..m
    w[i]   ancho de la pieza de tipo i
    b[i]   cantidad de piezas de tipo i pedidas
    M      cantidad de bobinas madre disponibles, j = 1..M (por defecto, sum_i b[i])

Variables:
    x[j]    binaria: 1 si se usa la bobina madre j
    c[i,j]  entera >= 0: cantidad de piezas de tipo i que salen de la bobina madre j

Opción "a":
    min  sum_j x[j]
    s.a. sum_i w[i] * c[i,j] <= W        para todo j   (ancho)
         sum_j c[i,j] >= b[i]            para todo i   (demanda)
         sum_i c[i,j] <= M * x[j]        para todo j   (uso)

Opción "b": las de "a" y además
         x[j] <= sum_i c[i,j]            para todo j
         x[j] >= x[j+1]                  para todo j = 1..M-1

En el código los índices empiezan en 0.
"""

from __future__ import annotations

import gurobipy as gp
from gurobipy import GRB

from construir_instancia import Instancia


def construir_modelo(inst: Instancia, M: int | None = None, opcion: str = "a"):
    """Arma el modelo (sin resolverlo) y devuelve (modelo, x, c)."""
    if opcion not in ("a", "b"):
        raise ValueError(f'opcion debe ser "a" o "b", no {opcion!r}.')
    if M is None:
        M = sum(inst.b)

    tipos = range(inst.m)
    madres = range(M)

    modelo = gp.Model(f"CSP_{inst.nombre}_{opcion}")

    x = modelo.addVars(madres, vtype=GRB.BINARY, name="x")
    c = modelo.addVars(tipos, madres, vtype=GRB.INTEGER, lb=0, name="c")

    modelo.setObjective(x.sum(), GRB.MINIMIZE)

    modelo.addConstrs(
        (gp.quicksum(inst.w[i] * c[i, j] for i in tipos) <= inst.W for j in madres),
        name="ancho",
    )
    modelo.addConstrs(
        (c.sum(i, "*") >= inst.b[i] for i in tipos),
        name="demanda",
    )
    modelo.addConstrs(
        (c.sum("*", j) <= M * x[j] for j in madres),
        name="uso",
    )

    if opcion == "b":
        modelo.addConstrs(
            (x[j] <= c.sum("*", j) for j in madres),
            name="uso_minimo",
        )
        modelo.addConstrs(
            (x[j] >= x[j + 1] for j in range(M - 1)),
            name="orden",
        )

    modelo.update()
    return modelo, x, c
