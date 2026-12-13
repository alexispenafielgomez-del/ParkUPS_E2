# ParkUPS_E2 — Prototipo Distribuido de Gestión de Parqueaderos

Prototipo de sistema distribuido desarrollado en Python utilizando sockets **TCP** y **UDP** para la gestión en tiempo real de zonas de parqueo, control de acceso en garitas, paneles de visualización y administración remota.

## Arquitectura del Proyecto

```text
ParkUPS_E2/
├── central/
│   ├── __init__.py
│   └── servidor.py        # Servidor central (TCP garitas: 5000, UDP paneles: 5001, TCP admin: 5002)
├── garita/
│   ├── __init__.py
│   └── simulador.py       # Simulador de garitas (envío de eventos ENTRADA/SALIDA vía TCP)
├── panel/
│   ├── __init__.py
│   └── cliente.py         # Panel de ocupación (recepción de estado vía UDP y detección de pérdidas)
├── admin/
│   ├── __init__.py
│   └── cliente.py         # Cliente administrador (consultas, bloqueos y ajuste de capacidades)
├── comun/
│   ├── __init__.py
│   └── protocolo.py       # Estructuras JSON, constantes y utilidades compartidas
└── prueba_zona_llena.py   # Script de prueba funcional exclusivo del Entregable 2 (validación NACK)
```

## Puertos y Protocolos

- **TCP 5000 (`garita/simulador.py`):** Registro de eventos de entrada y salida de vehículos (`ACK` / `NACK`).
- **UDP 5001 (`panel/cliente.py`):** Difusión periódica del estado de zonas y garitas hacia los paneles.
- **TCP 5002 (`admin/cliente.py`):** Consultas administrativas, bloqueo/desbloqueo y cambio de capacidad.

## Requisitos

- **Python 3.8 o superior** (sin dependencias externas; utiliza exclusivamente la biblioteca estándar: `socket`, `threading`, `json`, `argparse`, `uuid`, `datetime`).
- Conectividad de red entre nodos (probado en entorno distribuido **Windows** como servidor y **Ubuntu VirtualBox** como clientes).

## Instrucciones de Ejecución

Reemplaza `<IP_SERVIDOR>` por la dirección IP del equipo donde corre el servidor central (por ejemplo, `192.168.100.89` o `127.0.0.1` en local).

### 1. Iniciar el Servidor Central (Windows / Host)

    python -m central.servidor --host 0.0.0.0 --perdida 0

Para las pruebas de tolerancia a pérdida de paquetes UDP (10 % y 30 %):

    python -m central.servidor --host 0.0.0.0 --perdida 0.1
    python -m central.servidor --host 0.0.0.0 --perdida 0.3

### 2. Iniciar las Garitas (Ubuntu / Clientes)

Abrir una terminal independiente por cada garita:

    python3 -m garita.simulador --host <IP_SERVIDOR> --garita G1 --zona A
    python3 -m garita.simulador --host <IP_SERVIDOR> --garita G2 --zona B
    python3 -m garita.simulador --host <IP_SERVIDOR> --garita G3 --zona C

### 3. Iniciar los Paneles de Ocupación

Abrir una terminal por cada panel:

    python3 -m panel.cliente --host <IP_SERVIDOR> --port-udp 5001

### 4. Iniciar el Cliente Administrador

    python3 -m admin.cliente --host <IP_SERVIDOR> --port 5002

Comandos disponibles dentro del cliente administrador:
- `CONSULTAR` — Muestra el estado de todas las zonas.
- `CONSULTAR <ZONA>` — Muestra el detalle de una zona específica (ej. `CONSULTAR C`).
- `CAPACIDAD <ZONA> <N>` — Modifica la capacidad máxima de una zona (ej. `CAPACIDAD C 25`).
- `BLOQUEAR <ZONA>` — Bloquea el ingreso de vehículos a la zona indicada.
- `DESBLOQUEAR <ZONA>` — Habilita nuevamente la zona.
- `HISTORIAL <N>` — Lista los últimos `N` eventos registrados.

## Pruebas Exclusivas del Entregable 2

### Prueba de Zona Llena (`prueba_zona_llena.py`)

Envía eventos consecutivos hasta alcanzar la capacidad límite de una zona para comprobar la respuesta `ACK` mientras hay cupo y el rechazo `NACK` (`ZONA_LLENA`) cuando se agotan los espacios:

    python3 prueba_zona_llena.py --host <IP_SERVIDOR>

### Captura y Análisis de Tráfico (Wireshark / `dumpcap`)

Comandos utilizados en Ubuntu para capturar el tráfico TCP y UDP:

    sudo dumpcap -i enp0s3 -f "tcp port 5000 or tcp port 5002" -w /tmp/parkups_tcp.pcapng
    sudo dumpcap -i enp0s3 -f "udp port 5001" -w /tmp/parkups_udp.pcapng
