# Step 1 (chapter 1): the purchase sends the email itself, so the buyer waits for the mail server.
from flask import Flask, request

from comun import enviar_correo, guardar_compra

app = Flask(__name__)


@app.post("/comprar")
def comprar():
    compra = guardar_compra(request.get_json())
    enviar_correo(compra)  # espera al servidor de correo
    return {"estado": "compra hecha", "pedido": compra["id"]}


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
