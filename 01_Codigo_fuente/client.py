import sys

import Ice
import ReservaLab


DIRECCION = "ReservaLab:tcp -h 127.0.0.1 -p 10000"


def mostrar_bloques(servicio):
    """RF01. Consulta al servidor y numera los bloques para elegirlos en el menú."""
    bloques = servicio.consultarDisponibilidad()
    if not bloques:
        print("No hay bloques registrados.")
        return bloques

    print(f"\n{'Nro.':<6}{'Sala':<14}{'Hora':<10}Estado")
    print("-" * 42)
    for numero, bloque in enumerate(bloques, start=1):
        estado = "Disponible" if bloque.disponible else "Reservado"
        print(f"{numero:<6}{bloque.sala:<14}{bloque.hora:<10}{estado}")
    return bloques


def menu(servicio, id_estudiante):
    while True:
        print(f"\nReservaLab  |  Estudiante {id_estudiante}")
        print("1. Consultar disponibilidad   2. Reservar   3. Cancelar   4. Salir")
        opcion = input("Seleccione una opción: ").strip()
        if opcion == "4":
            return
        if opcion not in ("1", "2", "3"):
            print("Seleccione una opción del 1 al 4.")
            continue

        bloques = mostrar_bloques(servicio)
        if opcion == "1" or not bloques:
            continue

        try:
            numero = int(input("Número de bloque (0 para volver): "))
        except ValueError:
            print("Ingrese un número entero.")
            continue
        if numero == 0:
            continue
        if not 1 <= numero <= len(bloques):
            print("El número no corresponde a un bloque de la lista.")
            continue

        # Los números son locales. El servidor recibe la sala y la hora reales.
        bloque = bloques[numero - 1]
        if opcion == "2":
            # RF02. El servidor decide si el bloque sigue disponible.
            respuesta = servicio.reservar(bloque.sala, bloque.hora, id_estudiante)
        else:
            # RF03. El servidor compara el ID con el titular de la reserva.
            respuesta = servicio.cancelar(bloque.sala, bloque.hora, id_estudiante)
        print(f"{bloque.sala}  {bloque.hora}  |  {respuesta}")


def main():
    with Ice.initialize(sys.argv) as comunicador:
        proxy = comunicador.stringToProxy(DIRECCION)
        servicio = ReservaLab.ServicioReservasPrx.checkedCast(proxy)
        if servicio is None:
            print("El objeto remoto no implementa ServicioReservas.")
            return 1

        print(f"Cliente Python conectado a {DIRECCION}")
        id_estudiante = input("ID del estudiante: ").strip()
        while not id_estudiante:
            print("El ID es obligatorio.")
            id_estudiante = input("ID del estudiante: ").strip()
        menu(servicio, id_estudiante)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Ice.ConnectionRefusedException:
        print("Conexión rechazada. Compruebe que ./server esté activo en el puerto 10000.")
        sys.exit(1)
    except Ice.LocalException as error:
        print(f"Error de Ice: {error}")
        print("Consulte la disponibilidad antes de repetir la operación.")
        sys.exit(1)
    except (EOFError, KeyboardInterrupt):
        print("\nCliente cerrado.")
