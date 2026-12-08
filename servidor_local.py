"""Servicio HTTP LOCAL del agente. Escucha SOLO en este equipo (127.0.0.1).

    python servidor_local.py          -> http://127.0.0.1:8000
Comprobar el puerto:   netstat -ano | findstr :8000     (debe decir 127.0.0.1, no 0.0.0.0)

Si alguien pone HOST_LOCAL=0.0.0.0 (abrir a la red), exige API_KEY_LOCAL; sin ella no arranca.
"""
import hmac
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

import agente_local

HOST = os.getenv("HOST_LOCAL", "127.0.0.1")
PUERTO = int(os.getenv("PUERTO_LOCAL", "8000"))
LLAVE = os.getenv("API_KEY_LOCAL", "")
LOOPBACK = HOST in ("127.0.0.1", "localhost", "::1")

app = FastAPI(title="Agente lavandería (local)", docs_url=None, redoc_url=None, openapi_url=None)


class Pregunta(BaseModel):
    mensaje: str = Field(min_length=1, max_length=500)
    chat_id: int = 0
    sesion: int = 1


def _autorizar(x_api_key: str):
    if not LOOPBACK and not hmac.compare_digest(x_api_key.encode(), LLAVE.encode()):
        raise HTTPException(401, "llave no válida")


@app.get("/salud")
def salud():
    m = agente_local._modelo()
    return {"modo": "local", "modelo": m.nombre, "dispositivo": m.dispositivo,
            "escucha": HOST, "solo_este_equipo": LOOPBACK}


@app.post("/preguntar")
def preguntar(p: Pregunta, x_api_key: str = Header(default="")):
    _autorizar(x_api_key)
    respuesta, met = agente_local.responder_con_metricas(p.chat_id, p.mensaje, p.sesion)
    return {"respuesta": respuesta, "latencia_ms": met["ms_total"], "herramienta": met.get("herramienta")}


if __name__ == "__main__":
    import uvicorn
    if not LOOPBACK and not LLAVE:
        raise SystemExit("HOST_LOCAL abre el servicio a la red: define también API_KEY_LOCAL.")
    destino = "SOLO este equipo" if LOOPBACK else "¡ATENCIÓN! visible desde la red"
    print(f"Escuchando en {HOST}:{PUERTO} ({destino})")
    uvicorn.run(app, host=HOST, port=PUERTO, log_level="info")
