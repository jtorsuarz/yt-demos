# Step 2 (chapter 2): one change from step 1. The purchase leaves a note in the «correos» queue
# and answers at once. publicar() creates the queue as durable and each note as persistent, both saved to
# disk, so the notes survive a RabbitMQ restart (chapter 5 shows this function).
import json

import pika
from flask import Flask, request

from comun import RABBIT, guardar_compra

app = Flask(__name__)


def publicar(cola, compra):
    conexion = pika.BlockingConnection(pika.ConnectionParameters(RABBIT))
    canal = conexion.channel()
    canal.queue_declare(queue=cola, durable=True)  # la cola, guardada en el disco
    canal.basic_publish(
        exchange="",
        routing_key=cola,
        body=json.dumps(compra),
        properties=pika.BasicProperties(delivery_mode=pika.DeliveryMode.Persistent),  # y cada nota, también
    )
    conexion.close()


@app.post("/comprar")
def comprar():
    compra = guardar_compra(request.get_json())
    publicar("correos", compra)  # deja la nota en la cola
    return {"estado": "compra hecha", "pedido": compra["id"]}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
