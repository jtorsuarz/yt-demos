"""Clasificacion del torneo de karts de la clase de Lucia.

Demo del video 1 de la serie (Que es Docker y para que sirve).

  GET  /                                 muestra la clasificacion
  POST /carrera?nombre=Lucia&posicion=1  apunta una carrera

Necesita tres cosas que el codigo no lleva consigo:
  - Python 3.10 o superior: `match` llego en la 3.10 (PEP 634).
  - Una pieza que programaron otros: psycopg (requirements.txt), para hablar
    con la base de datos.
  - La base de datos (PostgreSQL). Por defecto la busca por el nombre `db`,
    el del servicio en compose.yaml.
Si la base de datos no esta, la web arranca igual y lo dice (503).
"""
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import psycopg

DB_URL = os.environ.get("DB_URL", "host=db user=postgres password=torneo dbname=postgres connect_timeout=3")
PORT = int(os.environ.get("PORT", "8000"))


def puntos(posicion: int) -> int:
    match posicion:
        case 1:
            return 10
        case 2:
            return 6
        case 3:
            return 4
        case _:
            return 1


def conectar() -> psycopg.Connection:
    conexion = psycopg.connect(DB_URL, autocommit=True)
    conexion.execute("CREATE TABLE IF NOT EXISTS carreras (nombre TEXT, puntos INTEGER)")
    return conexion


def clasificacion() -> str:
    with conectar() as conexion:
        filas = conexion.execute(
            "SELECT nombre, SUM(puntos) AS total FROM carreras GROUP BY nombre ORDER BY total DESC"
        ).fetchall()
    if not filas:
        return "Clasificacion vacia: todavia no hay carreras.\n"
    return "".join(f"{i}. {nombre}: {total} puntos\n" for i, (nombre, total) in enumerate(filas, start=1))


class Torneo(BaseHTTPRequestHandler):
    def responder(self, codigo: int, texto: str) -> None:
        cuerpo = texto.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def sin_base_de_datos(self) -> None:
        self.responder(503, "No encuentro la base de datos: las carreras no tienen donde guardarse.\n")

    def do_GET(self) -> None:
        if urlparse(self.path).path != "/":
            self.responder(404, "No existe.\n")
            return
        try:
            self.responder(200, clasificacion())
        except psycopg.OperationalError:
            self.sin_base_de_datos()

    def do_POST(self) -> None:
        url = urlparse(self.path)
        datos = parse_qs(url.query)
        posicion_texto = datos.get("posicion", [""])[0]
        if url.path != "/carrera" or "nombre" not in datos or not posicion_texto.isdigit():
            self.responder(400, "Usa POST /carrera?nombre=<nombre>&posicion=<numero>\n")
            return
        nombre, posicion = datos["nombre"][0], int(posicion_texto)
        try:
            with conectar() as conexion:
                conexion.execute("INSERT INTO carreras VALUES (%s, %s)", (nombre, puntos(posicion)))
        except psycopg.OperationalError:
            self.sin_base_de_datos()
            return
        self.responder(200, f"{nombre}: +{puntos(posicion)} puntos\n")


if __name__ == "__main__":
    print(f"Clasificacion en marcha en el puerto {PORT}", flush=True)
    HTTPServer(("0.0.0.0", PORT), Torneo).serve_forever()
