"""Shared helpers for every step of the demo.

The mail server is simulated: «sending» an email waits SEGUNDOS_CORREO seconds (a slow mail server)
and then writes the email as a text file into /buzon. Only the RabbitMQ code in the paso*.py files
is the subject of the video; this file stands in for a database and a real mail server.
"""
import json
import os
import time
import uuid
from pathlib import Path

RABBIT = os.environ.get("RABBIT", "rabbitmq")
SEGUNDOS_CORREO = float(os.environ.get("SEGUNDOS_CORREO", "20"))
BUZON = Path(os.environ.get("BUZON", "/buzon"))
DATOS = Path(os.environ.get("DATOS", "/datos"))

# The simulated mail server only knows these domains; any other address fails every time
# (A note with a misspelt address, such as «gmial.com», can never go out).
DOMINIOS_QUE_EXISTEN = {"example.com", "gmail.com", "hotmail.com", "outlook.com", "yahoo.es", "instituto.es"}


def guardar_compra(datos):
    """Stores the purchase (one JSON line per purchase) and returns it with its id."""
    compra = {"id": uuid.uuid4().hex[:8], "correo": datos["correo"], "producto": datos.get("producto", "entrada")}
    DATOS.mkdir(parents=True, exist_ok=True)
    with open(DATOS / "compras.jsonl", "a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(compra) + "\n")
    return compra


def enviar_correo(compra):
    """Simulated slow mail server: waits, then leaves the email with the ticket in /buzon."""
    dominio = compra["correo"].rsplit("@", 1)[-1].lower()
    time.sleep(SEGUNDOS_CORREO)
    if (BUZON / "CAIDO").exists():  # chapter 5: the mail server is down while this file exists (README)
        raise ConnectionError("el servidor de correo no responde")
    if dominio not in DOMINIOS_QUE_EXISTEN:
        raise ValueError(f"el servidor de correo no conoce el dominio {dominio!r}")
    BUZON.mkdir(parents=True, exist_ok=True)
    (BUZON / f"{compra['id']}.txt").write_text(
        f"Para: {compra['correo']}\nAquí tienes tu entrada del concierto. Pedido {compra['id']}.\n",
        encoding="utf-8",
    )
    print(f"correo enviado: pedido {compra['id']} -> {compra['correo']}", flush=True)


def ya_enviado(compra):
    """True when this purchase already has its email in /buzon (a redelivered note)."""
    return (BUZON / f"{compra['id']}.txt").exists()
