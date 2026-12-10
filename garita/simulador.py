
import socket
import argparse
import time
import random
import threading
import uuid

from datetime import datetime, timezone

from comun.protocolo import enviar_tcp, recibir_tcp, enviar_udp


# ==========================================
# GENERACION DE PLACAS
# ==========================================

def generar_placa():
    letras = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    numeros = "0123456789"

    return (
        random.choice(letras)
        + random.choice(letras)
        + random.choice(letras)
        + "-"
        + "".join(random.choices(numeros, k=4))
    )


# ==========================================
# CONEXION TCP
# ==========================================

def conectar_tcp(host, puerto):

    for intento in range(1, 4):

        try:
            conexion = socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            )

            conexion.settimeout(10)
            conexion.connect((host, puerto))

            print("Conectado al servidor central.")
            return conexion

        except OSError as error:

            print(f"Intento {intento}/3 fallido: {error}")

            try:
                conexion.close()
            except (UnboundLocalError, OSError):
                pass

            if intento < 3:
                time.sleep(2 ** intento)

    return None


# ==========================================
# LATIDOS UDP
# ==========================================

def enviar_latidos(host, puerto, garita_id, intervalo, detener):

    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    while not detener.is_set():

        timestamp = datetime.now(timezone.utc).isoformat()

        mensaje = {
            "tipo": "LATIDO",
            "garita_id": garita_id,
            "garita": garita_id,
            "timestamp": timestamp,
            "ts": timestamp
        }

        try:
            enviar_udp(udp, mensaje, (host, puerto))
        except OSError as error:
            print("Error enviando latido:", error)

        detener.wait(intervalo)

    udp.close()


# ==========================================
# CREACION DE EVENTOS
# ==========================================

def crear_evento(args, movimiento, placa, tipo_vehiculo):

    timestamp = datetime.now(timezone.utc).isoformat()

    evento_id = str(uuid.uuid4())

    return {
        "tipo": "EVENTO",

        # Identificacion del evento
        "id_evento": evento_id,

        # Identificacion de la garita
        "garita_id": args.garita,
        "garita": args.garita,

        # Datos del vehiculo
        "placa": placa,
        "tipo_vehiculo": tipo_vehiculo,

        # Datos de la zona y movimiento
        "zona_id": args.zona,
        "zona": args.zona,
        "tipo_evento": movimiento,
        "mov": movimiento,

        # Fecha y hora
        "timestamp": timestamp,
        "ts": timestamp
    }


# ==========================================
# SIMULACION DE EVENTOS
# ==========================================

def ejecutar_garita(args):

    detener = threading.Event()

    hilo_latidos = threading.Thread(
        target=enviar_latidos,
        args=(
            args.host,
            args.port_udp,
            args.garita,
            args.intervalo,
            detener
        ),
        daemon=True
    )

    hilo_latidos.start()

    conexion = conectar_tcp(
        args.host,
        args.port_tcp
    )

    if conexion is None:
        detener.set()
        print("No fue posible conectar con el servidor.")
        return

    # Vehiculos que esta garita conoce localmente.
    vehiculos = {}

    try:

        while True:

            if not vehiculos:
                movimiento = "ENTRADA"
            else:
                movimiento = random.choice(
                    ["ENTRADA", "SALIDA"]
                )

            if movimiento == "ENTRADA":

                placa = generar_placa()

                tipo_vehiculo = random.choice([
                    "AUTOMOVIL",
                    "MOTOCICLETA",
                    "CAMIONETA"
                ])

            else:

                placa = random.choice(list(vehiculos.keys()))
                tipo_vehiculo = vehiculos[placa]

            # Se genera una sola vez para conservar el mismo
            # identificador si necesitamos reenviar el evento.
            evento = crear_evento(
                args,
                movimiento,
                placa,
                tipo_vehiculo
            )

            enviado = False

            for intento in range(1, 4):

                try:

                    if conexion is None:
                        conexion = conectar_tcp(
                            args.host,
                            args.port_tcp
                        )

                    if conexion is None:
                        break

                    enviar_tcp(conexion, evento)
                    respuesta = recibir_tcp(conexion)

                    print("\nEvento enviado:")
                    print(evento)

                    print("\nRespuesta central:")
                    print(respuesta)

                    if respuesta.get("tipo") == "ACK":

                        if movimiento == "ENTRADA":
                            vehiculos[placa] = tipo_vehiculo

                        elif movimiento == "SALIDA":
                            vehiculos.pop(placa, None)

                    enviado = True
                    break

                except (ConnectionError, OSError, ValueError) as error:

                    print(
                        f"Error de comunicación, intento "
                        f"{intento}/3: {error}"
                    )

                    if conexion is not None:
                        conexion.close()
                        conexion = None

                    if intento < 3:
                        time.sleep(2 ** intento)

            if not enviado:
                print("No se pudo entregar el evento:", evento["id_evento"])

            time.sleep(60 / args.tasa)

    except KeyboardInterrupt:
        print("\nGarita detenida.")

    finally:

        detener.set()

        if conexion is not None:
            conexion.close()


# ==========================================
# PARAMETROS
# ==========================================

def main():

    parser = argparse.ArgumentParser(
        description="Simulador de garita ParkUPS"
    )

    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port-tcp", type=int, default=5000)
    parser.add_argument("--port-udp", type=int, default=5001)

    parser.add_argument("--garita", required=True)

    parser.add_argument(
        "--zona",
        choices=["A", "B", "C"],
        required=True
    )

    parser.add_argument("--tasa", type=float, default=6)
    parser.add_argument("--intervalo", type=int, default=2)

    args = parser.parse_args()

    if args.tasa <= 0 or args.intervalo <= 0:
        parser.error(
            "La tasa y el intervalo deben ser mayores que cero."
        )

    ejecutar_garita(args)


if __name__ == "__main__":
    main()

