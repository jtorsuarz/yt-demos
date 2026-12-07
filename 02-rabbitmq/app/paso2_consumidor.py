# Step 2 (chapter 2; chapter 3 shows its failure): the consumer takes each note from «correos» and sends its email.
# auto_ack=True: RabbitMQ deletes the note as soon as it delivers it (chapter 3 shows the cost). No basic_qos here:
# with automatic acknowledgements there is no prefetch limit «by definition» (docs: confirms), so RabbitMQ pushes
# every note it can at once, as the video says.
import json

import pika

from comun import RABBIT, enviar_correo


def al_llegar(canal, entrega, propiedades, cuerpo):
    enviar_correo(json.loads(cuerpo))


conexion = pika.BlockingConnection(pika.ConnectionParameters(RABBIT))
canal = conexion.channel()
canal.queue_declare(queue="correos", durable=True)
canal.basic_consume(queue="correos", on_message_callback=al_llegar, auto_ack=True)
print("consumidor esperando notas en «correos»", flush=True)
canal.start_consuming()
