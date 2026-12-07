"""Un programa que lee el topic «partidas». Su grupo (GRUPO) tiene su propio offset, guardado en Kafka.

docker compose run --rm ranking               (grupo «ranking»)
docker compose run --rm ranking --fallo       (el error de julio: las victorias en equipo suman la mitad)
docker compose run --rm ranking --de-cero     (borra el ranking antes de leer: para rehacerlo tras mover el offset)
docker compose run --rm antitrampas           (grupo nuevo: empieza por la partida más antigua guardada)
"""
import json
import os
import sys
import time
from pathlib import Path

from confluent_kafka import Consumer

GRUPO = os.environ["GRUPO"]
FALLO = "--fallo" in sys.argv      # simula el error de julio en el ranking
DE_CERO = "--de-cero" in sys.argv  # empieza el ranking de cero antes de volver a leer
TEMPORADA = os.environ.get("TEMPORADA", time.strftime("%Y-%m"))  # el ranking es por temporadas de un mes
GUARDADO = Path(os.environ.get("DATOS", "/datos")) / f"{GRUPO}.json"


def cargar():
    if DE_CERO or not GUARDADO.exists():
        return {}
    return json.loads(GUARDADO.read_text())


def trabajar(partida, puntos_por_partida):
    if GRUPO != "ranking":
        print(f"[{GRUPO}] partida {partida['id']} de {partida['jugador']}: leída")
        return
    if partida.get("temporada") != TEMPORADA:
        return  # otra temporada: no cuenta en este ranking
    puntos = partida["puntos"]
    if FALLO and partida["en_equipo"]:
        puntos //= 2
    # Cada partida se apunta por su id: si llega dos veces, no suma dos veces.
    puntos_por_partida[partida["id"]] = [partida["jugador"], puntos]
    GUARDADO.write_text(json.dumps(puntos_por_partida))
    total = sum(p for jugador, p in puntos_por_partida.values() if jugador == partida["jugador"])
    print(f"[ranking] {partida['jugador']}: {total} puntos")


lector = Consumer({
    "bootstrap.servers": os.environ.get("KAFKA", "kafka:9092"),
    "group.id": GRUPO,                # el nombre con el que lee: Kafka guarda un offset por grupo
    "auto.offset.reset": "earliest",  # grupo nuevo: la más antigua guardada (por defecto, solo las nuevas)
    "enable.auto.commit": False,      # el offset se apunta a mano, después de terminar
})
lector.subscribe(["partidas"])
puntos_por_partida = cargar()

try:
    while True:
        evento = lector.poll(1.0)
        if evento is None:
            continue
        if evento.error():
            print(evento.error())
            continue
        partida = json.loads(evento.value())
        trabajar(partida, puntos_por_partida)
        lector.commit(message=evento, asynchronous=False)  # «hasta aquí, terminado»
except KeyboardInterrupt:
    pass
finally:
    lector.close()
