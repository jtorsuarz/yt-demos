"""Buys tickets against the running shop and prints how long each purchase took.

Usage (from the host, with a step running):
    docker compose run --rm comprar                       # 3 purchases in parallel
    docker compose run --rm comprar 600                   # the Friday rush: 600 purchases
    docker compose run --rm comprar 1 pablo@gmial.com     # an address that can never get its email
"""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

TIENDA = os.environ.get("TIENDA", "http://tienda:8000")


def una_compra(numero, correo, producto):
    datos = json.dumps({"correo": correo, "producto": producto}).encode()
    peticion = urllib.request.Request(f"{TIENDA}/comprar", data=datos, headers={"Content-Type": "application/json"})
    inicio = time.monotonic()
    try:
        with urllib.request.urlopen(peticion, timeout=120) as respuesta:
            cuerpo = json.loads(respuesta.read())
    except Exception as error:  # step 1 with the mail server down: the purchase fails
        print(f"compra {numero}: falla en {time.monotonic() - inicio:.1f} s ({error})", flush=True)
        return
    print(f"compra {numero}: {cuerpo['estado']} en {time.monotonic() - inicio:.1f} s (pedido {cuerpo['pedido']})", flush=True)


if __name__ == "__main__":
    cuantas = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    correo = sys.argv[2] if len(sys.argv) > 2 else "sara@example.com"
    producto = sys.argv[3] if len(sys.argv) > 3 else "entrada"
    with ThreadPoolExecutor(max_workers=min(cuantas, 20)) as hilos:
        for numero in range(1, cuantas + 1):
            hilos.submit(una_compra, numero, correo, producto)
