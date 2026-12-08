"""Registro de auditoría local (JSON por línea) SIN datos personales.

Guarda qué pasó (modelo, herramienta, tiempos, dispositivo), nunca el texto de los
mensajes ni los precios dichos al cliente. El identificador del cliente se guarda
como huella (SHA-256 con sal), no en claro. La carpeta logs/ está en .gitignore.

Ver los últimos eventos:   python auditoria.py [N]
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

RUTA = Path(os.getenv("AUDITORIA_RUTA", "logs/auditoria.jsonl"))
SAL = os.getenv("AUDIT_SALT", "local")

# Campos que NUNCA se escriben aunque alguien los pase por error
PROHIBIDOS = {"mensaje", "texto", "respuesta", "pregunta", "nombre", "telefono", "args", "resultado"}


def huella(valor) -> str:
    return hashlib.sha256(f"{SAL}:{valor}".encode()).hexdigest()[:10]


def registrar(evento: str, **campos) -> dict:
    fila = {"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "evento": evento}
    for k, v in campos.items():
        if k in PROHIBIDOS:
            continue
        fila[k] = huella(v) if k == "chat" else v
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    with open(RUTA, "a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")
    return fila


def ultimos(n: int = 10) -> list[dict]:
    if not RUTA.exists():
        return []
    with open(RUTA, encoding="utf-8") as f:
        lineas = f.readlines()[-n:]
    return [json.loads(x) for x in lineas if x.strip()]


def _mostrar(n: int):
    filas = ultimos(n)
    if not filas:
        print(f"(sin eventos en {RUTA})")
        return
    print(f"Auditoría: {RUTA}  (últimos {len(filas)} eventos, sin datos personales)")
    for r in filas:
        resto = {k: v for k, v in r.items() if k not in ("ts", "evento")}
        print(f"{r['ts'][11:23]}  {r['evento']:<11} " + "  ".join(f"{k}={v}" for k, v in resto.items()))


if __name__ == "__main__":
    _mostrar(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
