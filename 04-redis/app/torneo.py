"""Código del vídeo «Qué es Redis y cuándo usarlo»: la web del torneo de Nerea.

Cada función con «Código N» es la que se ve en pantalla en el vídeo.
"""
import json
import os
import threading

import psycopg
import redis

r = redis.Redis(host=os.environ.get("REDIS_HOST", "localhost"), port=6379, decode_responses=True)
DB = os.environ.get("DATABASE_URL", "postgresql://torneo:torneo@localhost:5432/torneo")

# La consulta lenta: recorre todas las partidas y suma los puntos de cada jugador.
CONSULTA_LENTA = """
    SELECT jugador, SUM(puntos) AS puntos
    FROM partidas
    GROUP BY jugador
    ORDER BY puntos DESC
    LIMIT 10
"""

# Solo para la demo: cuántas veces se ha ido a la base de datos.
_contador = {"consultas": 0}
_contador_lock = threading.Lock()


def consultas_hechas():
    return _contador["consultas"]


def reiniciar_contador():
    with _contador_lock:
        _contador["consultas"] = 0


def calcular_clasificacion():
    with _contador_lock:
        _contador["consultas"] += 1
    with psycopg.connect(DB) as conn:
        return [[jugador, int(puntos)] for jugador, puntos in conn.execute(CONSULTA_LENTA)]


# Código 1 (capítulo 3): guardar la respuesta en Redis. Todavía sin caducidad.
def clasificacion_sin_caducidad():
    copia = r.get("clasificacion")
    if copia is not None:                                  # está en Redis
        return json.loads(copia)
    datos = calcular_clasificacion()                       # consulta lenta, una vez
    r.set("clasificacion", json.dumps(datos))              # se queda para siempre
    return datos


# Código 2 (capítulo 4): lo mismo, con una sola cosa nueva: caduca en 30 s.
def clasificacion():
    copia = r.get("clasificacion")
    if copia is not None:
        return json.loads(copia)
    datos = calcular_clasificacion()
    r.set("clasificacion", json.dumps(datos), ex=30)       # caduca en 30 s
    return datos


# Código 3 (capítulo 5): al guardar una partida, borrar la copia.
def guardar_partida(jugador, puntos):
    with psycopg.connect(DB) as conn:
        conn.execute("INSERT INTO partidas (jugador, puntos) VALUES (%s, %s)",
                     (jugador, puntos))
    r.delete("clasificacion")                              # después de guardar, nunca antes


# Código 4 (capítulo 6): una lista que se ordena sola por puntos.
def sumar_puntos(jugador, puntos):
    r.zincrby("puntos", puntos, jugador)


def top10():
    return r.zrange("puntos", 0, 9, desc=True, withscores=True)


# Solo para la demo: el puesto de un jugador en la lista (1 = primero).
def puesto(jugador):
    rango = r.zrevrank("puntos", jugador)
    return None if rango is None else rango + 1


# Capítulo 7: si la lista no está en Redis (por ejemplo, sin diario y sin foto reciente), se rehace desde la base de datos.
def rehacer_puntos():
    r.delete("puntos")
    with psycopg.connect(DB) as conn:
        filas = conn.execute("SELECT jugador, SUM(puntos) FROM partidas GROUP BY jugador").fetchall()
    if filas:
        r.zadd("puntos", {jugador: int(puntos) for jugador, puntos in filas})
