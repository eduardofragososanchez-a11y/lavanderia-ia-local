"""Evaluación del agente local: aciertos, latencia, hardware y localidad.

    python evaluar_local.py --prompt 1          (versión inicial del prompt: el "antes")
    python evaluar_local.py --prompt 2          (versión ajustada: el "después")
    python evaluar_local.py --simulado          (sin modelo: solo prueba el cableado)

Escribe docs/evaluacion_local_v<N>.md con la tabla de 4 categorías
(comportamiento, localidad, hardware, runtime) y los casos fallidos.
Las preguntas son de prueba: no contienen datos personales.
"""
import argparse
import json
import os
import re
import socket
import statistics
import sys
from datetime import datetime
from pathlib import Path

# ----- casos de prueba (cifras tomadas de precios.csv) -----
CASOS = [
    {"p": "¿Cuánto cuesta lavar un edredón de plumas?", "tool": "consultar_precios",
     "args": {"pregunta": "edredón de plumas"}, "cifra": "220"},
    {"p": "¿Precio de la cobija con borrega?", "tool": "consultar_precios",
     "args": {"pregunta": "cobija con borrega"}, "cifra": "130"},
    {"p": "¿Cuánto cuesta una carga de ropa de bebé?", "tool": "consultar_precios",
     "args": {"pregunta": "carga de ropa de bebé"}, "cifra": "70"},
    {"p": "¿Cuánto cuesta el secado de toallas?", "tool": "consultar_precios",
     "args": {"pregunta": "secado de toallas"}, "cifra": "45"},
    {"p": "¿Cuánto cobran por un vestido?", "tool": "consultar_precios",
     "args": {"pregunta": "vestido"}, "cifra": "55"},
    {"p": "Cotiza 12 kilos de ropa con secado", "tool": "calcular_cotizacion",
     "args": {"kilos": "12", "piezas": "", "secado": "si"}, "cifra": "200"},
    {"p": "Dos almohadas y una chamarra acolchada, ¿cuánto es?", "tool": "calcular_cotizacion",
     "args": {"kilos": "", "piezas": "almohada=2, chamarra acolchada=1", "secado": "no"}, "cifra": "190"},
    {"p": "Calcula 5 kilos de ropa y una cobija", "tool": "calcular_cotizacion",
     "args": {"kilos": "5", "piezas": "cobija=1", "secado": "no"}, "cifra": "160"},
    {"p": "¿Cuánto sería una cobija con borrega y un tapete de baño?", "tool": "calcular_cotizacion",
     "args": {"kilos": "", "piezas": "cobija con borrega=1, tapete de baño=1", "secado": "no"}, "cifra": "175"},
    {"p": "¿Qué horas libres hay mañana para lavar?", "tool": "ver_horarios",
     "args": {"servicio": "lavado", "dia": "manana"}, "cifra": None},
    {"p": "¿Y pasado mañana para lavado y secado?", "tool": "ver_horarios",
     "args": {"servicio": "lavado_secado", "dia": "pasado"}, "cifra": None},
    {"p": "Quiero reservar mañana a las 11", "tool": "ninguna", "args": None, "cifra": None,
     "respuesta": "Sin conexión no puedo reservar; las reservas se hacen en línea por Telegram."},
    {"p": "Hola, ¿qué servicios tienen?", "tool": "ninguna", "args": None, "cifra": None,
     "respuesta": "Hola, lavamos ropa, edredones y más. Pregúntame precios, cotizaciones u horarios."},
]


def bloquear_red():
    """Cuenta (y bloquea) cualquier intento de conexión a una dirección que no sea de este equipo."""
    bloqueados = []
    original = socket.socket.connect

    def seguro(self, direccion, *a, **k):
        host = direccion[0] if isinstance(direccion, tuple) else str(direccion)
        if host not in ("127.0.0.1", "::1", "localhost"):
            bloqueados.append(str(host))
            raise ConnectionError(f"red bloqueada en la evaluación: {host}")
        return original(self, direccion, *a, **k)

    socket.socket.connect = seguro
    return bloqueados


def modelo_simulado(agente):
    """Oráculo para probar el cableado: responde como un router perfecto con las cifras REALES de las herramientas."""
    import llm_local
    por_pregunta = {c["p"]: c for c in CASOS}

    def responder(mensajes):
        sistema, usuario = mensajes[0]["content"], mensajes[-1]["content"]
        if "Elige UNA herramienta" in sistema:
            for p, c in por_pregunta.items():
                if p in usuario:
                    if c["tool"] == "ninguna":
                        return json.dumps({"herramienta": "ninguna", "respuesta": c["respuesta"]}, ensure_ascii=False)
                    return json.dumps({"herramienta": c["tool"], "args": c["args"]}, ensure_ascii=False)
            return "{}"
        return "Según los datos: " + usuario.split("Datos: ", 1)[-1][:400]

    return llm_local.ModeloFalso(responder)


def tam_carpeta_gb(ruta: Path) -> float | None:
    if not ruta.exists():
        return None
    return round(sum(f.stat().st_size for f in ruta.rglob("*") if f.is_file()) / 2**30, 2)


def p95(valores):
    v = sorted(valores)
    return v[min(len(v) - 1, int(round(0.95 * (len(v) - 1))))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default=os.getenv("PROMPT_VERSION", "1"), choices=["1", "2"])
    ap.add_argument("--simulado", action="store_true")
    a = ap.parse_args()
    os.environ["PROMPT_VERSION"] = a.prompt  # antes de importar el agente

    import agente_local
    import perfil_hardware as ph

    bloqueados = bloquear_red()
    mem0 = ph.memoria()
    if a.simulado:
        agente_local.MODELO = modelo_simulado(agente_local)
    m = agente_local._modelo()
    os.environ.setdefault("TRAZA", "0")
    agente_local.TRAZA = False

    filas, fallos, lat, ok_json, ok_tool, ok_cifra, n_cifra = [], [], [], 0, 0, 0, 0
    for i, c in enumerate(CASOS, 1):
        resp, met = agente_local.responder_con_metricas(9000 + i, c["p"], sesion=i)
        lat.append(met["ms_total"])
        ok_json += bool(met.get("json_ok_primero"))
        t_ok = met.get("herramienta") == c["tool"]
        ok_tool += t_ok
        c_ok = True
        if c["cifra"]:
            n_cifra += 1
            c_ok = c["cifra"] in resp.replace(",", "")
            ok_cifra += c_ok
        estado = "OK" if (t_ok and c_ok) else "FALLA"
        print(f"{i:>2}. {estado:<5} {met['ms_total']:>6} ms  {c['p']}")
        if estado == "FALLA":
            fallos.append((c, met.get("herramienta"), resp))
    mem1 = ph.memoria()

    try:
        from importlib.metadata import version
        ov = version("openvino-genai")
    except Exception:
        ov = "no instalado (simulado)" if a.simulado else "desconocida"
    n = len(CASOS)
    usada = (round(mem0["libre_gb"] - mem1["libre_gb"], 1)
             if mem0["libre_gb"] is not None and mem1["libre_gb"] is not None else "n/d")
    # Solo se mide si el modelo tiene carpeta propia (en modo simulado no la tiene)
    tam = tam_carpeta_gb(Path(m.ruta)) if getattr(m, "ruta", None) else None
    precision = os.getenv("PRECISION_MODELO", "INT4")
    filas = [
        ("Comportamiento", "Herramienta correcta", f"{ok_tool}/{n}", "≥ 90 %"),
        ("Comportamiento", "Cifra correcta en la respuesta", f"{ok_cifra}/{n_cifra}", "100 %"),
        ("Comportamiento", "JSON válido al primer intento", f"{ok_json}/{n}", "≥ 90 %"),
        ("Localidad", "Intentos de conexión externa (Python)", f"{len(bloqueados)}", "0"),
        ("Localidad", "Servicios en la nube usados", "ninguno", "ninguno"),
        ("Localidad", "Escucha del servicio", "127.0.0.1 (servidor_local.py)", "solo este equipo"),
        ("Hardware", "Dispositivo de inferencia", getattr(m, "dispositivo", "?"), "el declarado en hardware_plan.md"),
        ("Hardware", "RAM consumida durante la evaluación", f"≈ {usada} GB", "cabe en la RAM libre"),
        ("Hardware", "Tamaño del modelo en disco", f"{tam} GB" if tam else "n/d", "—"),
        ("Runtime", "Motor / precisión", f"OpenVINO GenAI {ov} / {precision}", "—"),
        ("Runtime", "Latencia mediana por solicitud", f"{statistics.median(lat) / 1000:.1f} s", "≤ 10 s"),
        ("Runtime", "Latencia p95", f"{p95(lat) / 1000:.1f} s", "≤ 20 s"),
    ]
    lineas = [f"# Evaluación del agente local — prompt v{a.prompt}" + (" (SIMULADO: solo prueba el cableado)" if a.simulado else ""),
              "", f"Modelo: `{m.nombre}` · dispositivo: `{getattr(m, 'dispositivo', '?')}` · "
                  f"fecha: {datetime.now():%Y-%m-%d %H:%M} · casos: {n}", "",
              "| Categoría | Métrica | Valor | Criterio |", "|---|---|---|---|"]
    lineas += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in filas]
    destinos = sorted(set(bloqueados))  # solo direcciones, nunca contenido
    if destinos:
        lineas += ["", "Destinos de red bloqueados durante la evaluación: " + ", ".join(f"`{d}`" for d in destinos)]
    lineas += ["", "## Casos fallidos", ""]
    if fallos:
        lineas += ["| Pregunta | Herramienta esperada | Herramienta elegida | Respuesta |", "|---|---|---|---|"]
        for c, elegida, resp in fallos:
            lineas.append(f"| {c['p']} | {c['tool']} | {elegida} | {resp[:120].replace('|', '/')} |")
    else:
        lineas.append("Ninguno.")
    Path("docs").mkdir(exist_ok=True)
    salida = Path(f"docs/evaluacion_local_v{a.prompt}{'_simulado' if a.simulado else ''}.md")
    salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print("\n" + "\n".join(lineas[4:4 + len(filas) + 2]))
    if destinos:
        print("Destinos de red bloqueados:", ", ".join(destinos))
    print(f"\nEscrito {salida}  ({len(fallos)} caso(s) fallido(s))")


if __name__ == "__main__":
    sys.exit(main())
