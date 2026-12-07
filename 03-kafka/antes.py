"""Antes: al acabar una partida, el juego avisa a tres programas, uno detrás de otro, y la partida no se guarda.

Se ejecuta sin Kafka:  docker compose run --rm antes   (o: python antes.py)
Al final llega el equipo de torneos y pide las partidas del último mes: no hay nada que leer.
"""
ranking = {}     # el ranking solo guarda puntos por jugador
medallas = []    # los logros solo guardan medallas
monedas = {}     # las recompensas solo guardan monedas


def sumar_al_ranking(partida):
    ranking[partida["jugador"]] = ranking.get(partida["jugador"], 0) + partida["puntos"]


def dar_logros(partida):
    if partida["puntos"] >= 200:
        medallas.append((partida["jugador"], "200 puntos"))


def dar_recompensas(partida):
    monedas[partida["jugador"]] = monedas.get(partida["jugador"], 0) + 10


def al_terminar(partida):
    sumar_al_ranking(partida)
    dar_logros(partida)
    dar_recompensas(partida)
    # y nada más: la partida no se guarda en ningún sitio


if __name__ == "__main__":
    for jugador, puntos in [("mateo", 200), ("noa", 120), ("mateo", 80)]:
        al_terminar({"jugador": jugador, "puntos": puntos, "en_equipo": False})
    print("ranking:", ranking)
    print("medallas:", medallas)
    print("monedas:", monedas)
    print("torneos pide las partidas del último mes:", "no hay ninguna guardada")
