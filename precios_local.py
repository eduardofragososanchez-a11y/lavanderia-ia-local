"""Precios SIN internet: lee precios.csv y busca por parecido de palabras.

No usa embeddings ni servicios en la nube. Tolera plurales y errores de escritura
(difflib). Si dos prendas empatan, devuelve las dos para que se pregunte cuál es.
"""
import csv
import difflib
import os
import re
import unicodedata
from pathlib import Path

RUTA = Path(os.getenv("PRECIOS_CSV", "precios.csv"))

# palabras que no ayudan a identificar una prenda
VACIAS = {
    "cuanto", "cuesta", "cuestan", "cobran", "cobra", "precio", "precios", "costo", "costos",
    "vale", "valen", "de", "del", "la", "el", "los", "las", "un", "una", "unos", "unas", "y", "e", "o",
    "por", "para", "con", "me", "mi", "tu", "su", "que", "es", "son", "en", "al", "lo", "quiero",
    "quisiera", "necesito", "saber", "dime", "dame", "lavar", "lavado", "lavan", "servicio", "hola",
    "favor", "pieza", "carga", "tienen", "hay", "sera", "seria", "como",
}


def norm(texto) -> str:
    t = unicodedata.normalize("NFD", str(texto).lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn").strip()


def _raiz(p: str) -> str:
    if p.endswith("es") and len(p) > 5:
        return p[:-2]
    if p.endswith("s") and len(p) > 3:
        return p[:-1]
    return p


def tokens(texto) -> list[str]:
    return [_raiz(p) for p in re.findall(r"[a-z0-9]+", norm(texto)) if p not in VACIAS and len(p) > 1]


def _coincide(t: str, conjunto: set[str]) -> bool:
    if t in conjunto:
        return True
    if len(t) >= 5:
        return bool(difflib.get_close_matches(t, conjunto, n=1, cutoff=0.84))
    return False


def cargar(ruta: Path | None = None) -> list[dict]:
    ruta = Path(ruta or RUTA)
    if not ruta.exists():
        raise FileNotFoundError(f"No encuentro {ruta}")
    with open(ruta, encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    for x in filas:
        x["precio"] = float(x["precio"])
    return filas


def filas_activas() -> list[dict]:
    """Mismo formato que la tabla precios_ropa de Supabase (lo usa calcular_cotizacion)."""
    return [{"prenda": x["prenda"], "servicio": x["servicio"], "precio": x["precio"],
             "unidad": x["unidad"]} for x in cargar()]


def buscar(pregunta: str, maximo: int = 6) -> list[dict]:
    q = tokens(pregunta)
    palabras = set(re.findall(r"[a-z0-9]+", norm(pregunta)))
    quiere_secado = any(p.startswith("sec") for p in palabras)
    quiere_lavado = any(p.startswith("lav") for p in palabras)
    if not q:
        return []
    puntuadas = []
    for x in cargar():
        en_prenda = set(tokens(x["prenda"]))
        en_desc = set(tokens(x.get("descripcion", "") + " " + x.get("notas", "")))
        aciertos = sum(1 for t in q if _coincide(t, en_prenda))
        if aciertos == 0:
            continue
        puntos = aciertos + 0.4 * sum(1 for t in q if not _coincide(t, en_prenda) and _coincide(t, en_desc))
        if x["servicio"] == "secado" and quiere_secado:
            puntos += 0.3
        if x["servicio"] == "lavado" and (quiere_lavado or not quiere_secado):
            puntos += 0.3
        puntuadas.append((puntos, -len(en_prenda), x))
    if not puntuadas:
        return []
    puntuadas.sort(key=lambda p: (p[0], p[1]), reverse=True)
    mejor = puntuadas[0][0]
    elegidas = [p for p in puntuadas if p[0] >= mejor - 0.25][:maximo]
    return [{"prenda": x["prenda"], "servicio": x["servicio"], "precio": x["precio"],
             "unidad": x["unidad"], "descripcion": x.get("descripcion", "")} for _, _, x in elegidas]
