"""Prueba local de RF02 con dos clientes Ice y el servidor de ReservaLab activo."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, BrokenBarrierError
from time import perf_counter_ns

import Ice
import ReservaLab
from client import DIRECCION


SALA, HORA = "Sala 01", "10:00"
IDS = ("EST001", "EST002")


def conectar(comunicador):
    proxy = comunicador.stringToProxy(DIRECCION).ice_invocationTimeout(10000)
    servicio = ReservaLab.ServicioReservasPrx.checkedCast(proxy)
    if servicio is None:
        raise RuntimeError("El servidor no implementa ServicioReservas.")
    return servicio


def disponible(servicio):
    for bloque in servicio.consultarDisponibilidad():
        if (bloque.sala, bloque.hora) == (SALA, HORA):
            return bloque.disponible
    raise RuntimeError("No se encontró el bloque de prueba.")


def solicitar(servicio, estudiante, salida):
    # Los dos hilos esperan aquí antes de invocar al servidor.
    salida.wait(timeout=10)
    inicio = perf_counter_ns()
    respuesta = servicio.reservar(SALA, HORA, estudiante)
    fin = perf_counter_ns()
    return inicio, fin, respuesta


def probar():
    print(f"ReservaLab   |   {SALA}   {HORA}   |   {DIRECCION}")
    with Ice.initialize([]) as a, Ice.initialize([]) as b:
        clientes = [conectar(a), conectar(b)]
        if not all(disponible(c) for c in clientes):
            print("Bloque ocupado. Se conservó la reserva existente sin hacer cambios.")
            return 1
        print("Ambos clientes ven el bloque disponible. Inicio coordinado.")
        salida = Barrier(2)
        with ThreadPoolExecutor(max_workers=2) as grupo:
            tareas = [grupo.submit(solicitar, c, i, salida) for c, i in zip(clientes, IDS)]
            resultados = [t.result() for t in tareas]

        origen = min(inicio for inicio, _, _ in resultados)
        for estudiante, (inicio, fin, mensaje) in zip(IDS, resultados):
            print(f"{estudiante}  {(inicio-origen)/1e6:8.3f} a {(fin-origen)/1e6:8.3f} ms   {mensaje}")
        # Los intervalos se miden en los clientes, no dentro del servidor.
        cruce = min(r[1] for r in resultados) - max(r[0] for r in resultados)
        print("Llamadas en curso al mismo tiempo:", "sí" if cruce > 0 else "no")

        mensajes = [r[2] for r in resultados]
        exito = "Reserva realizada correctamente."
        conflicto = "El bloque ya está reservado."
        if mensajes.count(exito) != 1 or mensajes.count(conflicto) != 1:
            print("Respuesta inesperada. Revisa el bloque en el menú.")
            return 1
        ganador = mensajes.index(exito)
        if any(disponible(c) for c in clientes):
            print("Hay diferencias en el estado del bloque. Revisa el menú.")
            return 1
        print(f"Una reserva confirmada para {IDS[ganador]}. Ambos clientes ven el bloque reservado.")

        # Liberar únicamente la reserva confirmada durante esta ejecución.
        respuesta = clientes[ganador].cancelar(SALA, HORA, IDS[ganador])
        print(f"{IDS[ganador]}  {respuesta}")
        if respuesta != "Reserva cancelada correctamente." or not all(disponible(c) for c in clientes):
            print("Revisa el estado del bloque antes de repetir.")
            return 1
        print("Estado final en ambos clientes: Disponible.")
        if cruce <= 0:
            print("Las llamadas fueron sucesivas. Repite para observar el solapamiento.")
            return 2
        return 0


if __name__ == "__main__":
    try:
        raise SystemExit(probar())
    except (Ice.LocalException, RuntimeError, BrokenBarrierError) as error:
        print(f"No se pudo completar la prueba. Consulta el bloque antes de repetir. {error}")
        raise SystemExit(1)
