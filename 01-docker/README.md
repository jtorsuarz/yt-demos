# Demo: Qué es Docker y para qué sirve

Código del vídeo 1 de la serie (Docker, RabbitMQ, Kafka, Redis). Es la clasificación del torneo de karts de Lucía: una web que tiene que funcionar el viernes en el ordenador del aula, con una base de datos que nadie quiere instalar. Todos los comandos y archivos que salen en el vídeo están aquí.

- `app.py`: la web de la clasificación. Necesita tres cosas que su código no lleva: Python 3.10 o posterior (puntúa los puestos con `match`, PEP 634), una pieza que programaron otros (`psycopg`, en `requirements.txt`) y una base de datos PostgreSQL, que busca con el nombre `db`. Sin la base de datos arranca igual y responde 503 «No encuentro la base de datos».
- `Dockerfile`: la receta (capítulo 2 del vídeo).
- `compose-sin-volumen.yaml`: las dos piezas escritas, sin volumen (capítulo 4).
- `compose.yaml`: el mismo archivo más el volumen, el único cambio (capítulo 5).

## Requisitos

- Docker instalado (Docker Desktop en Windows o Mac, Docker Engine en Linux).
- En PowerShell, usa `curl.exe` en lugar de `curl`.
- La primera ejecución descarga las imágenes `python:3.12-slim` y `postgres:17`.

## 1. «En mi máquina funciona» (capítulo 1)

Simula el portátil de Marcos, que tiene un Python más antiguo, ejecutando el mismo archivo con Python 3.8:

```bash
docker run --rm -v "$PWD":/app -w /app python:3.8-slim python app.py
```

Resultado esperado: un `SyntaxError` que señala la línea del `match`. Aunque el Python sea lo bastante nuevo, el siguiente error sería la pieza que falta, `psycopg`, y después la base de datos que falta.

Ahora dale a Marcos un Python lo bastante nuevo (3.12), todavía sin la pieza ni la base de datos:

```bash
docker run --rm -v "$PWD":/app -w /app python:3.12-slim python app.py
```

Resultado esperado: la línea del `match` ya se entiende, y la ejecución se para en el siguiente eslabón que falta, la pieza `psycopg` (un `ModuleNotFoundError`). Es el siguiente error del vídeo.

## 2. La imagen (capítulo 2)

Lucía construye la imagen una vez y la guarda en un archivo que puede pasar a otros:

```bash
docker build -t torneo:1 .
docker save -o torneo.tar torneo:1
```

La imagen se construye para el procesador del ordenador que la construye. Si el portátil de un compañero lleva otro tipo de chip (por ejemplo, un Mac ARM y un PC Intel), constrúyela para ese chip de forma explícita, por ejemplo `docker build --platform linux/amd64 -t torneo:1 .`; el vídeo no entra en ello (es otro vídeo).

## 3. El contenedor y su puerta (capítulo 3)

En el portátil de Marcos, solo con Docker instalado:

```bash
docker load -i torneo.tar
docker run -d --name torneo torneo:1
curl http://localhost:8000/        # no responde nadie: el contenedor no tiene puerta hacia fuera
docker rm -f torneo
docker run -d --name torneo -p 8000:8000 torneo:1
curl http://localhost:8000/        # 503: «No encuentro la base de datos...»
docker rm -f torneo
```

`-p 8000:8000` se lee «puerta 8000 de mi ordenador → puerta 8000 dentro del contenedor».

## 4. Dos piezas, un comando (capítulo 4)

A mano, dos contenedores necesitan dos comandos largos, y además una red compartida para que la web encuentre la base de datos por su nombre (`db`). Es el paso que el vídeo llama «y cómo se encuentran»:

```bash
docker network create torneo
docker run -d --name db --network torneo -e POSTGRES_PASSWORD=torneo postgres:17
docker run -d --name web --network torneo -p 8000:8000 torneo:1
curl http://localhost:8000/        # funciona cuando PostgreSQL ya ha arrancado (repite si da 503)
docker rm -f web db
docker network rm torneo
```

Quita `--network torneo` de uno de los dos (el comando que copió Marcos) y la web vuelve a responder 503. Compose lo deja todo escrito y crea la red por su cuenta:

```bash
docker compose -f compose-sin-volumen.yaml up -d
curl -X POST "http://localhost:8000/carrera?nombre=Lucia&posicion=1"
curl http://localhost:8000/        # «1. Lucia: 10 puntos»
```

La primera petición puede responder 503 durante unos segundos mientras arranca PostgreSQL; repítela.

## 5. Las carreras que desaparecen, y el volumen (capítulo 5)

Sin volumen, `down` borra los contenedores y `up` crea otros nuevos, así que la base de datos empieza vacía:

```bash
docker compose -f compose-sin-volumen.yaml down
docker compose -f compose-sin-volumen.yaml up -d
curl http://localhost:8000/        # «Clasificacion vacia»
docker compose -f compose-sin-volumen.yaml down
```

Con el volumen (`compose.yaml`), las carreras sobreviven:

```bash
docker compose up -d
curl -X POST "http://localhost:8000/carrera?nombre=Marcos&posicion=2"
docker compose down                # borra los contenedores, conserva el volumen «carreras»
docker compose up -d
curl http://localhost:8000/        # Marcos sigue ahí
```

Para borrarlo todo, volumen incluido (el error típico del capítulo 5 cuando se hace sin querer): `docker compose down -v`.

Un detalle del paso 5: la imagen de `postgres` declara su carpeta de datos como volumen anónimo, así que después de `down` las carreras antiguas no se borran del disco; se quedan en un volumen sin nombre que el contenedor nuevo no usa (`docker volume ls` lo muestra). El vídeo lo cuenta así.

## 6. El viernes: el ordenador del aula

Necesita Docker, `torneo.tar`, `compose.yaml` y la imagen `postgres:17`. Con internet, `docker compose up -d` descarga `postgres:17` la primera vez. Sin internet, Lucía lleva la imagen de la base de datos en un segundo archivo:

```bash
docker save -o postgres.tar postgres:17   # en el portátil de Lucía
docker load -i torneo.tar                 # en el ordenador del aula
docker load -i postgres.tar
docker compose up -d
```
