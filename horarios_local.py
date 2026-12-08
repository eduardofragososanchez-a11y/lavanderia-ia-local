"""Horarios libres SIN internet, calculados sobre el respaldo local (respaldo/*.csv).

Es una aproximación de la función horarios_disponibles de Supabase: usa las reservas
activas del último respaldo (python respaldo_local.py). Los datos pueden estar
desactualizados; por eso cada respuesta incluye la fecha del respaldo.

Reglas: bloques de 35 min, primer inicio 9:00, 19 inicios (último 19:30).
lavado_secado = lavadora libre en el bloque y secadora libre en el bloque siguiente.
"""
import csv
import os
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo(os.getenv("ZONA_HORARIA", "America/Mexico_City"))
except Exception:  # Windows sin tzdata
    TZ = timezone(timedelta(hours=-6))

DIR = Path(os.getenv("RESPALDO_DIR", "respaldo"))
BLOQUE = timedelta(minutes=35)
PRIMERA = time(9, 0)
N_BLOQUES = 19
ACTIVAS = {"pendiente_aprobacion", "aprobada"}


def _leer(nombre: str) -> list[dict]:
    ruta = DIR / f"{nombre}.csv"
    if not ruta.exists():
        raise FileNotFoundError(f"Falta {ruta}. Corre primero: python respaldo_local.py")
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def ahora() -> datetime:
    return datetime.now(TZ)


def dias(hoy: datetime | None = None) -> dict:
    d = (hoy or ahora()).date()
    return {"manana": d + timedelta(days=1), "pasado": d + timedelta(days=2)}


def fecha_respaldo() -> str:
    ruta = DIR / "reservas.csv"
    if not ruta.exists():
        return "sin respaldo"
    return datetime.fromtimestamp(ruta.stat().st_mtime, TZ).strftime("%Y-%m-%d %H:%M")


def _fecha_hora(texto: str) -> datetime:
    d = datetime.fromisoformat(texto)
    return d.replace(tzinfo=TZ) if d.tzinfo is None else d.astimezone(TZ)


def horas_libres(servicio: str, dia: str, hoy: datetime | None = None,
                 equipos: list[dict] | None = None, reservas: list[dict] | None = None) -> list[str]:
    fecha = dias(hoy)[dia]
    equipos = equipos if equipos is not None else _leer("equipos")
    reservas = reservas if reservas is not None else _leer("reservas")
    tipo = {str(e["id"]): e["tipo"] for e in equipos}
    ocupado: dict[str, list[tuple[datetime, datetime]]] = {}
    for r in reservas:
        if r["estado"] in ACTIVAS:
            ocupado.setdefault(str(r["equipo_id"]), []).append(
                (_fecha_hora(r["inicio"]), _fecha_hora(r["fin"])))

    def libre(eq_id: str, a: datetime, b: datetime) -> bool:
        return all(not (i < b and f > a) for i, f in ocupado.get(eq_id, []))

    lavadoras = [str(e["id"]) for e in equipos if e["tipo"] == "lavadora" and e.get("estado", "activo") == "activo"]
    secadoras = [str(e["id"]) for e in equipos if e["tipo"] == "secadora" and e.get("estado", "activo") == "activo"]
    inicio0 = datetime.combine(fecha, PRIMERA, tzinfo=TZ)
    horas = []
    for k in range(N_BLOQUES):
        a = inicio0 + k * BLOQUE
        b = a + BLOQUE
        if not any(libre(w, a, b) for w in lavadoras):
            continue
        if servicio == "lavado_secado" and not any(libre(s, b, b + BLOQUE) for s in secadoras):
            continue
        horas.append(a.strftime("%H:%M"))
    return horas
