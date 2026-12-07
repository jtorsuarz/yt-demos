"""Órdenes de la demo. Uso: docker compose run --rm app <orden> [número]"""
import sys
import threading
import time

import torneo

AYUDA = """Órdenes:
  sin-cache [n]   n visitas a la vez, todas a la base de datos (capítulo 1)
  sin-caducidad   la copia sin caducidad: no caduca nunca (capítulos 3 y 4)
  con-cache [n]   n visitas seguidas con la copia en Redis, que caduca en 30 s (capítulo 4)
  partida         Jaime gana 3 puntos: se guarda la partida y se borra la copia (capítulo 5)
  puntos          la lista que se ordena sola: Jaime gana 3 puntos (capítulos 6 y 7)
"""


def a_la_vez(n, visita):
    """Lanza n visitas que empiezan en el mismo instante y espera a que acaben todas."""
    salida = threading.Barrier(n)

    def una():
        salida.wait()
        visita()

    hilos = [threading.Thread(target=una) for _ in range(n)]
    inicio = time.perf_counter()
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()
    return time.perf_counter() - inicio


def puesto_en(clasificacion, jugador):
    for i, (nombre, puntos) in enumerate(clasificacion, start=1):
        if nombre == jugador:
            return f"puesto {i}, {puntos} puntos"
    return "fuera de los 10 primeros"


def informe(n, segundos):
    print(f"{n} visitas en {segundos:.2f} s; consultas a la base de datos: {torneo.consultas_hechas()}")


def main(argv):
    orden = argv[1] if len(argv) > 1 else "ayuda"
    n = int(argv[2]) if len(argv) > 2 else 50
    torneo.reiniciar_contador()

    if orden == "sin-cache":
        informe(n, a_la_vez(n, torneo.calcular_clasificacion))
    elif orden == "sin-caducidad":
        torneo.r.delete("clasificacion")
        torneo.clasificacion_sin_caducidad()
        print("TTL de la copia:", torneo.r.ttl("clasificacion"), "(-1 = no caduca nunca)")
    elif orden == "con-cache":
        torneo.r.delete("clasificacion")
        inicio = time.perf_counter()
        for _ in range(n):
            torneo.clasificacion()
        informe(n, time.perf_counter() - inicio)
        print("TTL de la copia (segundos que le quedan):", torneo.r.ttl("clasificacion"))
    elif orden == "partida":
        antes = torneo.clasificacion()
        print("Antes:", antes[:3], "· Jaime:", puesto_en(antes, "Jaime"))
        torneo.guardar_partida("Jaime", 3)
        print("¿Sigue la copia tras guardar?", torneo.r.exists("clasificacion") == 1)
        despues = torneo.clasificacion()
        print("Después:", despues[:3], "· Jaime:", puesto_en(despues, "Jaime"))
    elif orden == "puntos":
        if torneo.r.exists("puntos") == 0:
            print("La lista no está en Redis: se rehace desde la base de datos.")
            torneo.rehacer_puntos()
        torneo.guardar_partida("Jaime", 3)   # lo que no se puede perder, en la base de datos
        torneo.sumar_puntos("Jaime", 3)      # y la lista de Redis, al día
        for jugador, puntos in torneo.top10():
            print(f"{int(puntos):>8}  {jugador}")
        print("Jaime:", int(torneo.r.zscore("puntos", "Jaime")), "puntos, puesto", torneo.puesto("Jaime"))
    else:
        print(AYUDA)
        return 0 if orden == "ayuda" else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
