# Step 3 (chapter 3; also chapters 4 and 5: README): one change from step 2's consumer. It confirms (ack) after sending the email,
# not on delivery: auto_ack=True is gone and basic_ack comes after enviar_correo. If it dies before the ack,
# RabbitMQ puts the note back in the queue. If it dies after sending and before the ack, the email goes out
# twice: step 3b adds the check.
import json

import pika

from comun import RABBIT, enviar_correo


def al_llegar(canal, entrega, propiedades, cuerpo):
    enviar_correo(json.loads(cuerpo))
    canal.basic_ack(delivery_tag=entrega.delivery_tag)  # «hecho, ya puedes borrarla»


conexion = pika.BlockingConnection(pika.ConnectionParameters(RABBIT))
canal = conexion.channel()
canal.queue_declare(queue="correos", durable=True)
canal.basic_qos(prefetch_count=1)  # una nota cada vez: no la siguiente hasta el ack (not narrated)
canal.basic_consume(queue="correos", on_message_callback=al_llegar)
print("consumidor esperando notas en «correos» (ack tras enviar)", flush=True)
canal.start_consuming()
