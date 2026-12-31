import numpy as np
import networkx as nx
import pandas as pd
import heapq

grafo = nx.DiGraph()

def algoritmo_dijkstra(red: nx.DiGraph, inicial: int) -> tuple[list[float], list[int]]:
    """
    Este método implementa el algoritmo de Dijkstra. Toma el digrafo red y el nodo inicial,
    y devuelve (v,pred) dos listas donde v[n] es la distancia más corta de inicial a n
    y pred[n] es el nodo predecesor de n en ese camino más corto.

    Se asume que todas las aristas de red tienen pesos positivos, y que los nodos están nombrados de 0 a n-1,
    donde n es la cantidad de nodos. Además, las aristas tienen su peso definido en un atributo llamado 'weight'.
    """
    lista_nodos = list(red.nodes)
    v = []
    pred = []
    n = len(lista_nodos)
    for i in range(n):
        v.append(np.inf)
        pred.append(None)
    v[inicial] = 0
    #Ya tenemos los v y pred inicializados
    cola_prioridad = []
    for nodo in range(n):
        cola_prioridad.append((v[nodo],nodo)) #lo armamos así para poder heapificar los nodos ordenados por distancia
    heapq.heapify(cola_prioridad)
    eliminados = np.zeros(n)
    while len(cola_prioridad) > 0:
        mas_cercano = cola_prioridad[0][1] #el nodo d con menor v[d] hasta el momento
        v_mas_cercano = cola_prioridad[0][0]
        if eliminados[mas_cercano] > 0.5:  #si es > 0.5, es 1, y esto indica que el nodo ya se procesó y se eliminó (y la raíz actual tenía una distancia vieja)
            heapq.heappop(cola_prioridad)
        else:
            vecinos = list(red.neighbors(mas_cercano))
            for vecino in vecinos:
                if v_mas_cercano + red[mas_cercano][vecino]['weight'] < v[vecino]:
                    v[vecino] = v_mas_cercano + red[mas_cercano][vecino]['weight']
                    pred[vecino] = mas_cercano
                    heapq.heappush(cola_prioridad,(v[vecino],vecino))
            eliminados[mas_cercano] = 1
            heapq.heappop(cola_prioridad)
    return v,pred #funciona

def reconstruir_camino(origen: int, destino: int, pred: list[int]) -> list[int]:
    """
    Este es un método auxiliar que toma la lista de predecesores de cada nodo,
    el origen y el destino y arma el camino entre estos retrocediendo en la lista de predecesores.
    Se asume que el camino existe y puede ser reconstruido desde la lista de predecesores.
    """
    camino = []
    camino.append(destino)
    while pred[camino[0]] != origen:
        print(pred[camino[0]])
        camino.insert(0,pred[camino[0]])
    camino.insert(0,origen)
    return camino
    
def algoritmo_a_star(red: nx.DiGraph, inicial: int, destino: int) -> tuple[list[int],float]:
    """
    Este método toma el nx.Digraph red, cuyos nodos están numerados de 0 a |nodos|-1; el nodo inicial y el nodo destino.
    además, cada uno tiene un atributo "pos", un array de dos reales que define su ubicación en el plano.
    Cada arista tiene además un atributo 'weight', que debe ser su longitud para que siempre resulte mayor o igual
    a la distancia euclídea.
    """
    camino = []
    g = []
    h = []
    f = []
    nodos_procesados = []
    pred = []
    lista_nodos = list(red.nodes)
    n = len(lista_nodos)
    for j in range(n): 
        g.append(np.inf)
        h.append(np.linalg.norm(red.nodes[j]['pos']-red.nodes[destino]['pos'])) #usamos como estimación la distancia euclídea, que nunca sobreestima.
        f.append(-1)
        pred.append(None)
        nodos_procesados.append(False)
    h[destino] = 0
    g[inicial] = 0
    for j in range(n):
        f[j] = g[j] + h[j]
    cola_prioridad = [(f[nodo],nodo) for nodo in lista_nodos]
    heapq.heapify(cola_prioridad)
    while len(cola_prioridad) > 0:
        primero_cola = heapq.heappop(cola_prioridad)
        nodo_menor_f = primero_cola[1]
        if f[nodo_menor_f] == np.inf:
            print('No hay camino posible.')
            return [],-1
        if nodo_menor_f == destino:
            return reconstruir_camino(inicial,destino,pred), g[destino]
        if not nodos_procesados[nodo_menor_f]:
            vecinos = list(red.neighbors(nodo_menor_f))
            for vecino in vecinos:
                if g[nodo_menor_f] + red[nodo_menor_f][vecino]['weight'] < g[vecino]:
                    g[vecino] = g[nodo_menor_f] + red[nodo_menor_f][vecino]['weight']
                    f[vecino] = g[vecino] + h[vecino]
                    pred[vecino] = nodo_menor_f
                    #como el g baja y el h se mantiene, el f baja, y el nodo recién insertado siempre saldría antes que el original
                    heapq.heappush(cola_prioridad,(f[vecino],vecino))
            nodos_procesados[nodo_menor_f] = True

G = nx.DiGraph()
G.add_weighted_edges_from([(2,0,3),(2,3,1),(0,1,2),(3,0,1),(3,1,1)])
#v,pred = algoritmo_dijkstra(G,2)
#print(v,pred)
#print(reconstruir_camino(2,1,pred))

G.nodes[2]['pos'] = np.array([0,0])
G.nodes[3]['pos'] = np.array([0.25,-0.25])
G.nodes[0]['pos'] = np.array([0.25,0.25])
G.nodes[1]['pos'] = np.array([0.5,0])
G.add_node(4)
G.nodes[4]['pos'] = np.array([10,0])

camino_star, distancia = algoritmo_a_star(G,2,4)
print(camino_star,distancia)

#PENDIENTE: ESTUDIAR POR QUÉ EL ALGORITMO A* PROGRAMADO FUNCIONA