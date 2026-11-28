"""Genera una hora de lecturas sintéticas y las escribe en InfluxDB 3 Core."""
from __future__ import annotations

import os
import random
from datetime import datetime, timedelta, timezone

from influxdb_client_3 import InfluxDBClient3, Point

HOST = os.environ.get("INFLUX_HOST", "http://localhost:8181")
DATABASE = os.environ.get("INFLUX_DATABASE", "smartcity")
TOKEN = os.environ.get("INFLUX_TOKEN", "token-local")
INTERVALOS = int(os.environ.get("SIMULACION_MINUTOS", "60"))

SENSORES_TEMPERATURA = ("temp-001", "temp-002", "temp-003")
SENSORES_CO2 = ("co2-001", "co2-002", "co2-003")
SENSORES_AGUA = ("agua-001", "agua-002", "agua-003")


def puntos_temperatura(sensor_id: str, instante: datetime) -> Point:
    return (
        Point("temperatura_humedad")
        .tag("sensor_id", sensor_id)
        .field("temperatura", round(random.uniform(18, 32), 1))
        .field("humedad", round(random.uniform(30, 75), 1))
        .time(instante)
    )


def puntos_co2(sensor_id: str, instante: datetime) -> Point:
    return (
        Point("co2")
        .tag("sensor_id", sensor_id)
        .field("co2_ppm", random.randint(380, 1500))
        .time(instante)
    )


def puntos_agua(sensor_id: str, instante: datetime) -> Point:
    return (
        Point("calidad_agua")
        .tag("sensor_id", sensor_id)
        .field("ph", round(random.uniform(6.5, 8.5), 2))
        .field("temperatura", round(random.uniform(12, 28), 1))
        .field("cloro", round(random.uniform(0.1, 1.5), 2))
        .time(instante)
    )


def generar_puntos(ahora: datetime, minutos: int) -> list[Point]:
    puntos = []
    productores = (
        (SENSORES_TEMPERATURA, puntos_temperatura),
        (SENSORES_CO2, puntos_co2),
        (SENSORES_AGUA, puntos_agua),
    )
    for sensores, crear_punto in productores:
        for sensor in sensores:
            for minuto in range(minutos):
                instante = ahora - timedelta(minutes=minuto)
                puntos.append(crear_punto(sensor, instante))
    return puntos


def main() -> None:
    if INTERVALOS < 1:
        raise ValueError("SIMULACION_MINUTOS debe ser mayor que cero")
    ahora = datetime.now(timezone.utc)
    puntos = generar_puntos(ahora, INTERVALOS)
    cliente = InfluxDBClient3(host=HOST, database=DATABASE, token=TOKEN)
    try:
        cliente.write(record=puntos)
    finally:
        cliente.close()
    print(f"Carga completada: {len(puntos)} puntos para {len(SENSORES_TEMPERATURA) + len(SENSORES_CO2) + len(SENSORES_AGUA)} sensores.")
    print(f"Temperatura/humedad: {len(SENSORES_TEMPERATURA) * INTERVALOS}; CO₂: {len(SENSORES_CO2) * INTERVALOS}; calidad del agua: {len(SENSORES_AGUA) * INTERVALOS}.")
    print(f"Intervalo UTC: {ahora - timedelta(minutes=INTERVALOS - 1):%Y-%m-%dT%H:%M:%SZ} — {ahora:%Y-%m-%dT%H:%M:%SZ}")


if __name__ == "__main__":
    main()
