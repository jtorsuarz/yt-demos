# Qué es Redis y cuándo usarlo: la web del torneo de Nerea

Código del episodio 4 de la serie (Docker, RabbitMQ, Kafka, Redis). Es el código que se ve en el vídeo, y se ejecuta.

- `app/torneo.py`: las funciones del vídeo (Código 1 a 4).
- `app/demo.py`: órdenes para verlas funcionar.
- `db/init.sql`: la tabla de partidas, con 2 millones de partidas inventadas para que la suma tarde.
- `docker-compose.yml`: la base de datos (PostgreSQL), Redis y la app.

Solo necesitas Docker. Si nunca lo has usado, el episodio 1 de la serie explica qué es.

## Cómo se ejecuta

```bash
docker compose up -d db redis     # la primera vez tarda: carga los 2 millones de partidas
docker compose run --rm app sin-cache    # 50 visitas a la vez, todas a la base de datos
docker compose run --rm app sin-caducidad  # Código 1: la copia no caduca nunca (TTL -1)
docker compose run --rm app con-cache    # Código 2: 50 visitas, 1 consulta; la copia caduca en 30 s
docker compose run --rm app partida      # Código 3: Jaime gana 3 puntos, se borra la copia y sale primero
docker compose run --rm app puntos       # Código 4: la lista que se ordena sola, con el puesto de Jaime
docker compose down -v                   # al acabar: lo borra todo, datos incluidos
```

`docker compose run --rm app <orden> 200` cambia el número de visitas (50 por defecto; la base de datos acepta hasta 100 conexiones a la vez).

Los tiempos que imprime son los de tu máquina: el vídeo no da cifras medidas. La cuenta de consultas de arriba sale de leer el código, no de una ejecución: con caché, 1.

Jaime empieza 2 puntos por detrás del primero (`db/init.sql`): una victoria de 3 lo pone primero. `partida` y `puntos` le suman 3 cada vez que las ejecutas.

## Para ver el capítulo 7 (Redis se apaga)

```bash
docker compose run --rm app puntos       # crea la lista en Redis
docker compose kill redis                # lo apaga de golpe, sin despedirse
docker compose start redis
docker compose run --rm app puntos       # si Redis no llegó a hacer su foto, la lista no está y se rehace desde la base de datos
```

Por defecto, Redis guarda una foto en disco cada cierto tiempo: lo escrito desde la última foto se pierde al apagarlo de golpe, y `puntos` rehace la lista desde las partidas de la base de datos. Con `--appendonly yes` (el comentario de `docker-compose.yml`), Redis apunta cada cambio y la lista sigue.

## Límites

- El torneo, los jugadores y los puntos son inventados.
