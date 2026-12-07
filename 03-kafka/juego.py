"""Después: al acabar una partida, el juego escribe un evento en el topic «partidas». Uno. Y no avisa a nadie.

docker compose run --rm juego          -> 3 partidas
docker compose run --rm juego 3000     -> 3000 partidas (una muestra de la hora del viernes)
"""
import json
import os
import random
import sys
import time
import uuid

from confluent_kafka import KafkaError, KafkaException, Producer
from confluent_kafka.admin import AdminClient, NewTopic

KAFKA = os.environ.get("KAFKA", "kafka:9092")
TOPIC = "partidas"
TRES_MESES_MS = 90 * 24 * 60 * 60 * 1000
JUGADORES = ["mateo", "noa", "leo"]

productor = Producer({"bootstrap.servers": KAFKA})


def crear_topic():
    """Crea «partidas» con una sola lista (partición) y tres meses de vida, si aún no existe."""
    admin = AdminClient({"bootstrap.servers": KAFKA})
    if TOPIC in admin.list_topics(timeout=10).topics:
        return
    nuevo = NewTopic(
        TOPIC,
        num_partitions=1,      # una sola lista: los números van seguidos (repartir en varias, otro vídeo)
        replication_factor=1,  # un solo servidor en la demo; en producción lo habitual son 3 copias
        config={"retention.ms": str(TRES_MESES_MS)},  # cuántos días guarda: tres meses
    )
    try:
        admin.create_topics([nuevo])[TOPIC].result()
    except KafkaException as error:
        if error.args[0].code() != KafkaError.TOPIC_ALREADY_EXISTS:
            raise


def apuntado(error, evento):
    if error:
        print(f"NO apuntado: {error}")
    else:
        print(f"apuntado con el número {evento.offset()}")


def al_terminar(partida):
    productor.produce(TOPIC, value=json.dumps(partida), on_delivery=apuntado)
    productor.flush()  # espera a que Kafka confirme que el evento está guardado


if __name__ == "__main__":
    crear_topic()
    cuantas = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    for n in range(cuantas):
        al_terminar({
            "id": uuid.uuid4().hex[:8],
            "jugador": JUGADORES[n % len(JUGADORES)],
            "puntos": random.choice([80, 120, 200]),
            "en_equipo": n % 2 == 0,
            "temporada": time.strftime("%Y-%m"),  # la temporada del ranking: un mes
        })
