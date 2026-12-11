"""Genera un respaldo SINTETICO (datos inventados) en respaldo_demo/ para la demo.

Las fechas son relativas a hoy (manana y pasado manana), asi que conviene correrlo
justo antes de usar la demo.  Uso:

    python crear_respaldo_demo.py
    # y en .env:  RESPALDO_DIR=respaldo_demo

Equipos: 5 lavadoras y 5 secadoras. Algunos bloques de 35 min quedan ocupados en todas
las lavadoras (o secadoras) para que el agente descarte esas horas.
"""
import csv
import os
from datetime import datetime, time, timedelta
from pathlib import Path

DESTINO = Path(os.getenv("RESPALDO_DEMO_DIR", "respaldo_demo"))
BLOQUE = timedelta(minutes=35)
PRIMERA = time(9, 0)

# indice de bloque (0 = 09:00, 1 = 09:35, ...) ocupado por completo
LAVADORAS_OCUPADAS = {1: {4, 5, 11, 12}, 2: {2, 3, 8}}   # 1 = manana, 2 = pasado
SECADORAS_OCUPADAS = {2: {7}}


def main():
    hoy = datetime.now().date()
    equipos = [{"id": i, "tipo": "lavadora", "estado": "activo", "nombre": f"Lavadora {i}"} for i in range(1, 6)]
    equipos += [{"id": 5 + i, "tipo": "secadora", "estado": "activo", "nombre": f"Secadora {i}"} for i in range(1, 6)]

    reservas, n = [], 0

    def agregar(dia: int, k: int, tipo: str):
        nonlocal n
        inicio = datetime.combine(hoy + timedelta(days=dia), PRIMERA) + k * BLOQUE
        for e in (x for x in equipos if x["tipo"] == tipo):
            n += 1
            reservas.append({"id": n, "equipo_id": e["id"], "inicio": inicio.isoformat(timespec="minutes"),
                             "fin": (inicio + BLOQUE).isoformat(timespec="minutes"),
                             "estado": "aprobada", "cliente": f"cliente-demo-{n:02d}"})

    for dia, bloques in LAVADORAS_OCUPADAS.items():
        for k in sorted(bloques):
            agregar(dia, k, "lavadora")
    for dia, bloques in SECADORAS_OCUPADAS.items():
        for k in sorted(bloques):
            agregar(dia, k, "secadora")

    DESTINO.mkdir(exist_ok=True)
    for nombre, filas in (("equipos", equipos), ("reservas", reservas)):
        with open(DESTINO / f"{nombre}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
            w.writeheader()
            w.writerows(filas)
    print(f"Respaldo sintetico en {DESTINO}/  ({len(equipos)} equipos, {len(reservas)} reservas ficticias)")


if __name__ == "__main__":
    main()
