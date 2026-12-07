# Step 3b (extra, not on screen): one change from step 3. A redelivered note may already have its email (the
# consumer died after sending, before the ack), so it checks first and does not send it twice.
import json

import pika

from comun import RABBIT, enviar_correo, ya_enviado


def al_llegar(canal, entrega, propiedades, cuerpo):
    compra = json.loads(cuerpo)
    if not ya_enviado(compra):  # ¿ese pedido ya tiene su correo?
        enviar_correo(compra)
    canal.basic_ack(delivery_tag=entrega.delivery_tag)


conexion = pika.BlockingConnection(pika.ConnectionParameters(RABBIT))
canal = conexion.channel()
canal.queue_declare(queue="correos", durable=True)
canal.basic_qos(prefetch_count=1)  # una nota cada vez: no la siguiente hasta el ack (not narrated)
canal.basic_consume(queue="correos", on_message_callback=al_llegar)
print("consumidor esperando notas en «correos» (ack tras enviar, sin repetir correos)", flush=True)
canal.start_consuming()
