# Demo: Qué es RabbitMQ y cuándo usarlo

Código del vídeo 2 de la serie (Docker, RabbitMQ, Kafka, Redis). Es la tienda de entradas de Dani: el concierto de fin de curso, seiscientas entradas, la venta abre el viernes a las seis.

Cada paso cambia una sola cosa respecto al anterior (salvo `basic_qos(prefetch_count=1)` en `paso3`, que el vídeo no nombra: ver paso 4). Para verlo, compara los archivos: `diff app/paso2_consumidor.py app/paso3_consumidor.py`.

| Paso | Capítulo del vídeo | Qué cambia | Archivos |
|---|---|---|---|
| `paso1` | 1. ¿Qué pasa al pulsar «Comprar»? | La compra manda el correo y el comprador espera | `paso1_tienda_lenta.py` |
| `paso2` | 2. ¿Y si la web no esperara al correo? | La compra deja una nota en la cola `correos` (guardada en el disco); un consumidor manda el correo | `paso2_tienda.py`, `paso2_consumidor.py` |
| `paso3` | 3. ¿Y si el consumidor se cae a mitad? | El consumidor hace el ack después de enviar y pide una nota cada vez (`basic_qos(prefetch_count=1)`) | `paso3_consumidor.py` |
| `paso3` | 4. ¿Y si se venden seiscientas en diez minutos? | Nada en el código: se arrancan diez consumidores | `paso3_consumidor.py` |
| `paso3` | 5. ¿Y si se cae el servidor de correo? | Nada en el código: las notas esperan sin ack, también si se reinicia RabbitMQ | `paso3_consumidor.py`, `paso2_tienda.py` (`publicar`) |
| `paso3b` | Extra (no sale en pantalla) | Antes de enviar, mira si ese pedido ya tiene su correo, para no mandarlo dos veces | `paso3b_consumidor.py` |

## Antes de empezar

- Necesitas Docker con Docker Compose. Si no sabes qué es, empieza por el vídeo 1 de la serie, «Qué es Docker y para qué sirve».
- El servidor de correo es simulado (`app/comun.py`): «enviar» un correo espera `SEGUNDOS_CORREO` segundos (20 por defecto, como en el vídeo) y deja el correo como un archivo de texto en el volumen `buzon`. Mientras exista el archivo `CAIDO` en ese volumen, el servidor «está caído» y cada envío falla. Solo conoce los dominios de `DOMINIOS_QUE_EXISTEN`; con cualquier otro, como `gmial.com`, falla siempre. Las compras se guardan en el volumen `datos`. Lo real es el código de RabbitMQ.
- La imagen de RabbitMQ está fijada en `rabbitmq:4.1-management` para que la demo se comporte como en el vídeo.
- El panel de RabbitMQ está en http://localhost:15672 (usuario `guest`, contraseña `guest`). En «Queues» ves cuántas notas esperan en cada cola.

## Cómo se ejecuta cada paso

Arranca un paso (la primera vez descarga las imágenes y construye la de la app):

```sh
docker compose --profile paso1 up --build
```

En otra terminal, compra entradas contra la tienda que esté arrancada:

```sh
docker compose run --rm comprar                    # 3 compras a la vez
docker compose run --rm comprar 600                # la avalancha del viernes
```

Entre un paso y el siguiente, para y borra todo, para empezar con RabbitMQ vacío:

```sh
docker compose --profile paso1 down -v
```

### Qué mirar en cada paso

1. **paso1.** Cada compra tarda unos 20 s en responder: es lo que tarda el correo.
2. **paso2.** La compra responde al momento y el consumidor manda los correos de uno en uno. Lanza varias compras, para el consumidor a mitad de un correo (`docker compose --profile paso2 kill consumidor-2`) y arráncalo otra vez: las notas que RabbitMQ ya le había entregado no vuelven a la cola (con la confirmación automática se las entrega de golpe y las olvida), y esos correos no salen nunca. Es el fallo del capítulo 3.
3. **paso3.** Repite lo mismo con `consumidor-3`: las notas sin ack vuelven a la cola y los correos salen. Si lo paras justo después de enviar y antes del ack, la nota vuelve y ese correo sale dos veces (mira el volumen `buzon`); el perfil `paso3b` lo evita.
4. **Diez consumidores (capítulo 4).** Arranca el paso 3 con diez (`docker compose --profile paso3 up --build --scale consumidor-3=10`) y lanza `comprar 600`: en el panel, la cola se vacía unas diez veces más rápido que con uno. Como cada consumidor pide una nota cada vez (`basic_qos(prefetch_count=1)` en `paso3` y `paso3b`), ninguno acapara notas: cada uno coge la siguiente cuando termina, y la columna «Ready» del panel cuenta de verdad las que esperan. El vídeo no lo nombra; en el paso 2 no está, porque con la confirmación automática RabbitMQ no tiene ese límite y entrega de golpe.
5. **El correo caído (capítulo 5).** Con el paso 3 arrancado, apaga el servidor de correo simulado: `docker compose run --rm --entrypoint touch comprar /buzon/CAIDO`. Lanza compras: todas responden «compra hecha» y las notas se quedan en la cola, porque cada intento falla y no hay ack (el consumidor se reinicia y lo vuelve a intentar). Reinicia RabbitMQ (`docker compose --profile paso3 restart rabbitmq`): las notas siguen en la cola, porque la cola y cada nota se guardan en el disco. Enciende el correo otra vez (`docker compose run --rm --entrypoint rm comprar /buzon/CAIDO`) y los correos salen. Haz lo mismo con el paso 1: cada compra falla.

## Lo que este vídeo deja para otros

- Una nota que no puede salir nunca (`comprar 1 pablo@gmial.com`) vuelve a la cola una y otra vez: en esta demo, el consumidor se reinicia sin parar. Su arreglo, la cola de mensajes muertos, es otro vídeo.
- Por qué importa pedir una nota cada vez (`basic_qos(prefetch_count=1)`, ya en `paso3`) y cuántos consumidores poner, varias tareas por compra con un exchange y las colas que aguantan la caída de un servidor entero, también.

## Para seguir

- Documentación oficial: https://www.rabbitmq.com/docs
- Los tutoriales oficiales en Python, de los que salen las llamadas de este código: https://www.rabbitmq.com/tutorials
