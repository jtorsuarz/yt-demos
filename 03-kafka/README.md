# Demo: Qué es Kafka y cuándo usarlo

Código del vídeo 3 de la serie (Docker, RabbitMQ, Kafka, Redis). Es el juego de Carla: antes, al acabar una partida, el juego avisa a tres programas y la partida no se guarda; después, escribe un evento en el topic `partidas`, y cada programa lo lee a su ritmo, con su propio offset, y puede volver a leerlo.

Solo necesitas Docker con Docker Compose (cómo funciona Docker: vídeo 1 de la serie). Python, Kafka y la librería `confluent-kafka` van dentro de los contenedores.

| Archivo | Qué es |
|---|---|
| `antes.py` | Antes: `al_terminar()` llama al ranking, a los logros y a las recompensas, y la partida no se guarda. Cuando llega el equipo de torneos, no hay partidas que leer. No usa Kafka. |
| `juego.py` | Después: `al_terminar()` escribe un evento en `partidas` (una sola lista, tres meses de vida; cada partida lleva su temporada) y espera a que Kafka confirme que está guardado. |
| `lector.py` | Un programa que lee `partidas`. Su grupo (`GRUPO`) lleva su propio offset en Kafka, que apunta después de terminar. El ranking es por temporadas de un mes (`TEMPORADA`) y guarda los puntos por partida, así que una partida repetida no suma dos veces. |
| `docker-compose.yml` | Kafka (`apache/kafka:4.3.2`, un solo servidor), el juego y los grupos `ranking`, `logros`, `recompensas` y `antitrampas`. |

## Cómo se ejecuta

Cada paso del vídeo, en orden. Los lectores se paran con `Ctrl+C`.

```bash
# 0. Arranca Kafka (la primera vez descarga las imágenes)
docker compose up -d kafka

# 1. Antes: el juego avisa a tres programas y la partida no queda en ningún sitio
docker compose run --rm antes

# 2. Después: el juego escribe 3 partidas; cada una sale con su número (0, 1, 2)
docker compose run --rm juego

# 3. Cada grupo lee a su ritmo, con su propio offset.
docker compose run --rm logros
docker compose run --rm recompensas
docker compose run --rm ranking

# 4. El ranking «apagado una hora»: con ranking parado, se juegan más partidas.
#    Al volver, sigue desde su offset: lee solo las nuevas, sin perder ninguna.
docker compose run --rm juego 3000
docker compose run --rm ranking

#    Cuánto le falta a cada grupo (columna LAG) y por dónde va (CURRENT-OFFSET)
docker compose exec kafka /opt/kafka/bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 --describe --all-groups

# 5. Un grupo nuevo llega tarde. Por defecto Kafka le daría solo las partidas nuevas;
#    lector.py le dice que empiece por la más antigua guardada.
docker compose run --rm antitrampas

# 6. El error de julio y cómo se rehace el ranking de la temporada.
#    6a. El ranking cuenta mal: las victorias en equipo suman la mitad.
docker compose run --rm juego 6
docker compose run --rm ranking --fallo
#    6b. Con el ranking parado, su offset vuelve a lo más antiguo guardado...
docker compose exec kafka /opt/kafka/bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 --group ranking --topic partidas \
  --reset-offsets --to-earliest --execute
#    6c. ...y, con el código corregido (sin --fallo), lo rehace de cero.
#        Solo cuenta las partidas de esta temporada (TEMPORADA, por defecto el mes actual).
docker compose run --rm ranking --de-cero

# Limpiar todo (contenedores, partidas y ranking guardado)
docker compose --profile demo down -v
```

## Límites de la demo

- Un solo servidor de Kafka, así que cada evento tiene una sola copia (`replication_factor=1`). En producción lo habitual son tres copias en servidores distintos.
- El topic `partidas` tiene una sola lista (`num_partitions=1`), así que sus números van seguidos y un segundo programa con el mismo grupo se queda esperando sin leer. Repartir el trabajo entre varios lectores de un grupo necesita varias listas (particiones): es otro vídeo.
- El ranking se guarda en un archivo JSON en un volumen; en una app real sería una tabla de tu base de datos. Los logros, las recompensas y antitrampas solo imprimen la partida leída.
- Rehacer funciona porque el ranking puede empezar de cero (`--de-cero`) y Kafka aún guarda todas las partidas de la temporada (el topic guarda tres meses; la temporada dura uno). Un programa que da monedas o manda correos no se rehace así: releer las daría otra vez.
- El juego genera partidas de ejemplo (jugadores `mateo`, `noa` y `leo`, puntos al azar); no hay ningún juego real.
- Los programas están pensados para ejecutarse dentro de Docker Compose. Leen el servidor de la variable `KAFKA` (por defecto `kafka:9092`), pero Kafka anuncia la dirección `kafka:9092`, que desde fuera de los contenedores no existe: para ejecutarlos en tu máquina, añade a Kafka un segundo listener con `localhost`.
- Si paras un lector a lo bruto (sin `Ctrl+C`), Kafka tarda unos 45 s (el tiempo de sesión por defecto de la librería) en darlo por perdido; si arrancas otro del mismo grupo antes, espera sin leer hasta entonces.

Valores por defecto citados: `auto.offset.reset` es `latest` por defecto (documentación de Apache Kafka 4.3, «Consumer Configs»: https://kafka.apache.org/43/configuration/consumer-configs/).
