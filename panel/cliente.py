
import socket
import argparse
import os

from comun.protocolo import enviar_udp, recibir_udp


# ==========================================
# MOSTRAR ESTADO DEL PARQUEADERO
# ==========================================

def mostrar_estado(estado):

    os.system("cls" if os.name == "nt" else "clear")

    print("=" * 65)
    print("                 PARKUPS")
    print("             PANEL DE OCUPACION")
    print("=" * 65)

    print(f"Numero de secuencia: {estado.get('seq', 'N/D')}")

    print("\nESTADO DE LAS ZONAS")
    print("-" * 65)

    zonas = estado.get("zonas", {})

    for nombre, datos in zonas.items():

        print(f"\nZONA {nombre}")

        print(f"  Capacidad: {datos['capacidad']}")
        print(f"  Ocupados:  {datos['ocupados']}")
        print(f"  Libres:    {datos['libres']}")

        if datos.get("bloqueada"):
            print("  Estado:    BLOQUEADA")
        elif datos["libres"] == 0:
            print("  Estado:    LLENA")
        else:
            print("  Estado:    DISPONIBLE")

    print("\nESTADO DE LAS GARITAS")
    print("-" * 65)

    garitas = estado.get("garitas", {})

    if not garitas:
        print("No hay garitas registradas.")

    for nombre, estado_garita in garitas.items():

        print(f"  {nombre}: {estado_garita}")

    print("\n" + "=" * 65)


# ==========================================
# SUSCRIPCION Y RECEPCION UDP
# ==========================================

def iniciar_panel(host, puerto):

    cliente = socket.socket(
        socket.AF_INET,
        socket.SOCK_DGRAM
    )

    cliente.bind(("0.0.0.0", 0))

    ultimo_seq = None
    mensajes_perdidos = 0
    mensajes_atrasados = 0

    try:

        mensaje = {
            "tipo": "SUSCRIBIR"
        }

        enviar_udp(
            cliente,
            mensaje,
            (host, puerto)
        )

        print("Suscripcion enviada al servidor central.")
        print("Esperando actualizaciones...\n")

        while True:

            estado, direccion = recibir_udp(cliente)

            if estado.get("tipo") != "ESTADO":
                continue

            secuencia = estado.get("seq")

            if not isinstance(secuencia, int):
                continue

            if ultimo_seq is not None:

                if secuencia <= ultimo_seq:

                    mensajes_atrasados += 1
                    continue

                if secuencia > ultimo_seq + 1:

                    mensajes_perdidos += (
                        secuencia - ultimo_seq - 1
                    )

            ultimo_seq = secuencia

            mostrar_estado(estado)

            print(f"Mensajes UDP perdidos: {mensajes_perdidos}")

            print(
                "Mensajes atrasados o duplicados:",
                mensajes_atrasados
            )

            print(f"Servidor: {direccion[0]}:{direccion[1]}")

    except KeyboardInterrupt:

        print("\nPanel detenido.")

    except (OSError, ValueError) as error:

        print("Error en el panel:", error)

    finally:

        cliente.close()


# ==========================================
# PARAMETROS
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description="Panel de ocupacion ParkUPS"
    )

    parser.add_argument(
        "--host",
        default="127.0.0.1"
    )

    parser.add_argument(
        "--port-udp",
        type=int,
        default=5001
    )

    args = parser.parse_args()

    iniciar_panel(
        args.host,
        args.port_udp
    )


if __name__ == "__main__":
    main()
