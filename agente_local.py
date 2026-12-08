"""Agente LOCAL: mismo estilo de grafo, modelo OpenVINO y herramientas sobre CSV.

Flujo del grafo:   observar -> razonar -> (ejecutar -> redactar) -> guardar
- razonar:  el modelo local elige UNA herramienta y responde un JSON.
- ejecutar: corre la herramienta (precios.csv / respaldo local).
- redactar: el modelo local redacta la respuesta con los datos obtenidos.
Todo ocurre en este equipo: sin internet, sin Supabase, sin Gemini.

Uso:   python agente_local.py              (consola)
       python agente_local.py --diagrama   (genera docs/grafo_local.mmd y .png)
Variables: PROMPT_VERSION=1|2, TRAZA=1|0 (ver .env.example)
"""
import json
import os
import re
import sys
import time
from typing import TypedDict

try:  # el .env se carga ANTES de importar los demás módulos (leen variables al importarse)
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import auditoria
import herramientas_local as hl
import horarios_local
import llm_local

PROMPT_VERSION = os.getenv("PROMPT_VERSION", "1")
TRAZA = os.getenv("TRAZA", "1") == "1"
MODELO = None  # se crea al primer uso (o lo reemplazan las pruebas)

CATALOGO = """Eres el asistente de una lavandería. Elige UNA herramienta para atender al cliente.
Herramientas:
- consultar_precios(pregunta): precio de una prenda o servicio.
- calcular_cotizacion(kilos, piezas, secado): total a pagar. kilos: número; piezas: "nombre=cantidad, ..."; secado: "si" o "no".
- ver_horarios(servicio, dia): horas libres. servicio: lavado o lavado_secado; dia: manana o pasado.
- ninguna(respuesta): saludos o temas sin herramienta; escribe aquí la respuesta.
Responde SOLO con un JSON en una línea, por ejemplo: {"herramienta": "consultar_precios", "args": {"pregunta": "..."}}"""

REGLAS_V2 = """
Reglas:
1) El precio de UNA prenda o servicio -> consultar_precios.
2) Totales, kilos o varias prendas -> calcular_cotizacion (nunca sumes tú).
3) Horas libres -> ver_horarios.
4) Reservar NO es posible sin conexión: usa ninguna y explica que las reservas se hacen en línea por Telegram.
5) JSON válido, comillas dobles, sin texto antes ni después.
Ejemplos:
Cliente: ¿cuánto cuesta una cobija?
{"herramienta": "consultar_precios", "args": {"pregunta": "cobija"}}
Cliente: cotiza 12 kilos con secado y una cobija
{"herramienta": "calcular_cotizacion", "args": {"kilos": "12", "piezas": "cobija=1", "secado": "si"}}
Cliente: dos almohadas y una chamarra acolchada, ¿cuánto es?
{"herramienta": "calcular_cotizacion", "args": {"kilos": "", "piezas": "almohada=2, chamarra acolchada=1", "secado": "no"}}
Cliente: ¿qué horas hay libres pasado mañana para lavar y secar?
{"herramienta": "ver_horarios", "args": {"servicio": "lavado_secado", "dia": "pasado"}}
Cliente: quiero reservar mañana a las 11
{"herramienta": "ninguna", "respuesta": "Sin conexión no puedo reservar; las reservas se hacen en línea por Telegram."}"""

SISTEMA_ROUTER = CATALOGO + (REGLAS_V2 if PROMPT_VERSION == "2" else "")

SISTEMA_REDACTAR = ("Eres el asistente de una lavandería. Responde en español, breve y amable, "
                    "usando SOLO los datos dados. Copia las cifras exactamente; no inventes nada.")


class Estado(TypedDict, total=False):
    chat_id: int
    mensaje: str
    historial: list
    contexto: str
    llamada: dict | None
    resultado: dict | None
    respuesta: str
    metricas: dict


def _modelo():
    global MODELO
    if MODELO is None:
        MODELO = llm_local.ModeloLocal()
    return MODELO


def _t(nodo: str, detalle: str = ""):
    if TRAZA:
        print(f"   → {nodo}{': ' + detalle if detalle else ''}")


def extraer_json(texto: str):
    """Toma el primer objeto JSON del texto del modelo; None si no hay uno válido."""
    i, j = texto.find("{"), texto.rfind("}")
    if i < 0 or j <= i:
        return None
    try:
        obj = json.loads(texto[i:j + 1])
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def validar(obj: dict | None) -> dict | None:
    """Acepta solo herramientas conocidas y descarta argumentos inventados."""
    if not obj:
        return None
    nombre = str(obj.get("herramienta", "")).strip()
    if nombre == "ninguna":
        return {"herramienta": "ninguna", "respuesta": str(obj.get("respuesta") or "").strip()}
    if nombre not in hl.FUNCIONES:
        return None
    args = obj.get("args") if isinstance(obj.get("args"), dict) else {}
    limpios = {k: str(v) for k, v in args.items() if k in hl.ARGUMENTOS[nombre] and v is not None}
    return {"herramienta": nombre, "args": limpios}


def _llm(mensajes, max_tokens, estado_metricas: dict, fase: str):
    m = _modelo()
    r = m.generar(mensajes, max_new_tokens=max_tokens)
    estado_metricas["ms_llm"] = estado_metricas.get("ms_llm", 0) + r["ms"]
    estado_metricas["llamadas_llm"] = estado_metricas.get("llamadas_llm", 0) + 1
    auditoria.registrar("modelo", fase=fase, modelo=m.nombre, dispositivo=m.dispositivo,
                        ms=r["ms"], tokens=r["tokens"])
    return r


# ---------- nodos ----------
def observar(state: Estado):
    d = horarios_local.dias()
    ctx = (f"Hoy es {horarios_local.ahora():%d/%m/%Y}. Mañana={d['manana']:%d/%m}, pasado mañana={d['pasado']:%d/%m}. "
           "Modo sin conexión: no se pueden crear reservas.")
    auditoria.registrar("solicitud", chat=state["chat_id"], entrada_chars=len(state["mensaje"]))
    _t("observar", "modo sin conexión")
    return {"contexto": ctx, "llamada": None, "resultado": None, "respuesta": "",
            "metricas": {"ms_llm": 0, "llamadas_llm": 0, "json_ok_primero": None, "herramienta": None}}


def razonar(state: Estado):
    met = dict(state["metricas"])
    previo = "".join(f"{'Cliente' if t['rol'] == 'u' else 'Asistente'}: {t['texto']}\n"
                     for t in (state.get("historial") or [])[-4:])
    usuario = (f"{state['contexto']}\n" + (f"Conversación previa:\n{previo}" if previo else "")
               + f"Cliente: {state['mensaje']}")
    msgs = [{"role": "system", "content": SISTEMA_ROUTER}, {"role": "user", "content": usuario}]
    r = _llm(msgs, 120, met, "router")
    llamada = validar(extraer_json(r["texto"]))
    met["json_ok_primero"] = llamada is not None
    if llamada is None:  # un reintento, avisando del error
        msgs += [{"role": "assistant", "content": r["texto"]},
                 {"role": "user", "content": "Eso no fue un JSON válido con una herramienta conocida. "
                                             "Responde SOLO el JSON."}]
        r = _llm(msgs, 120, met, "router_reintento")
        llamada = validar(extraer_json(r["texto"]))
    if llamada is None:
        llamada = {"herramienta": "ninguna", "respuesta": ""}
        met["herramienta"] = "fallo_json"
        _t("razonar", f"JSON inválido ({r['ms']} ms)")
        return {"llamada": llamada, "metricas": met,
                "respuesta": "Perdona, no pude entender la solicitud. ¿Puedes repetirla de otra forma?"}
    met["herramienta"] = llamada["herramienta"]
    _t("razonar", f"herramienta={llamada['herramienta']} ({r['ms']} ms)")
    if llamada["herramienta"] == "ninguna":
        return {"llamada": llamada, "metricas": met,
                "respuesta": llamada["respuesta"] or "¿En qué te puedo ayudar con precios, cotizaciones u horarios?"}
    return {"llamada": llamada, "metricas": met}


def tras_razonar(state: Estado):
    return "guardar" if state["llamada"]["herramienta"] == "ninguna" else "ejecutar"


def ejecutar(state: Estado):
    ll = state["llamada"]
    t0 = time.perf_counter()
    try:
        res = hl.FUNCIONES[ll["herramienta"]](**ll["args"])
        ok = True
    except Exception as e:  # una herramienta nunca tumba al agente
        res, ok = {"error": str(e)[:200]}, False
    ms = round((time.perf_counter() - t0) * 1000)
    auditoria.registrar("herramienta", nombre=ll["herramienta"], ok=ok and "error" not in res, ms=ms)
    _t("ejecutar", f"{ll['herramienta']} ({ms} ms)")
    return {"resultado": res}


def garantizar_cifras(texto: str, res: dict, nombre: str) -> str:
    """Ajuste (PROMPT_VERSION=2): si el modelo omite o cambia las cifras, se añaden las reales."""
    if res.get("total") is not None:
        cifra = f"{res['total']:g}"
        if cifra not in texto.replace(",", ""):
            texto += f" Total: ${cifra}."
    elif res.get("coincidencias"):
        precios = [f"{x['precio']:g}" for x in res["coincidencias"]]
        if not any(p in texto for p in precios):
            x = res["coincidencias"][0]
            texto += f" {x['prenda']}: ${x['precio']:g} por {x['unidad']}."
    elif res.get("horas_libres"):
        if not any(h in texto for h in res["horas_libres"]):
            texto += " Horas libres: " + ", ".join(res["horas_libres"][:8]) + "."
    return texto


def redactar(state: Estado):
    met = dict(state["metricas"])
    res = state["resultado"] or {}
    if res.get("error"):
        _t("redactar", "error de herramienta")
        return {"respuesta": f"No pude resolverlo: {res['error']}", "metricas": met}
    msgs = [{"role": "system", "content": SISTEMA_REDACTAR},
            {"role": "user", "content": f"Pregunta del cliente: {state['mensaje']}\n"
                                        f"Datos: {json.dumps(res, ensure_ascii=False)}"}]
    r = _llm(msgs, 160, met, "redactar")
    texto = r["texto"] or "No pude redactar la respuesta."
    if PROMPT_VERSION == "2":
        texto = garantizar_cifras(texto, res, state["llamada"]["herramienta"])
    _t("redactar", f"{r['ms']} ms")
    return {"respuesta": texto, "metricas": met}


def guardar(state: Estado):
    hist = (state.get("historial") or []) + [
        {"rol": "u", "texto": state["mensaje"]}, {"rol": "a", "texto": state["respuesta"]}]
    _t("guardar")
    return {"historial": hist[-20:]}


def definir_grafo():
    from langgraph.graph import StateGraph, START, END
    g = StateGraph(Estado)
    for n, f in [("observar", observar), ("razonar", razonar), ("ejecutar", ejecutar),
                 ("redactar", redactar), ("guardar", guardar)]:
        g.add_node(n, f)
    g.add_edge(START, "observar")
    g.add_edge("observar", "razonar")
    g.add_conditional_edges("razonar", tras_razonar, ["ejecutar", "guardar"])
    g.add_edge("ejecutar", "redactar")
    g.add_edge("redactar", "guardar")
    g.add_edge("guardar", END)
    return g


def construir():
    from langgraph.checkpoint.memory import InMemorySaver
    return definir_grafo().compile(checkpointer=InMemorySaver())


_GRAFO = None


def responder_con_metricas(chat_id: int, mensaje: str, sesion: int = 1) -> tuple[str, dict]:
    global _GRAFO
    if _GRAFO is None:
        _GRAFO = construir()
    cfg = {"configurable": {"thread_id": f"local-{chat_id}-{sesion}"}}
    t0 = time.perf_counter()
    estado = _GRAFO.invoke({"chat_id": chat_id, "mensaje": mensaje}, cfg)
    met = dict(estado["metricas"])
    met["ms_total"] = round((time.perf_counter() - t0) * 1000)
    auditoria.registrar("respuesta", chat=chat_id, ms_total=met["ms_total"],
                        herramienta=met.get("herramienta"), respuesta_chars=len(estado["respuesta"]))
    return estado["respuesta"], met


def responder(chat_id: int, mensaje: str, sesion: int = 1) -> str:
    return responder_con_metricas(chat_id, mensaje, sesion)[0]


def diagrama():
    from pathlib import Path
    g = definir_grafo().compile().get_graph()
    Path("docs").mkdir(exist_ok=True)
    Path("docs/grafo_local.mmd").write_text(g.draw_mermaid(), encoding="utf-8")
    print("Escrito docs/grafo_local.mmd")
    try:
        Path("docs/grafo_local.png").write_bytes(g.draw_mermaid_png())
        print("Escrito docs/grafo_local.png")
    except Exception as e:
        print("El PNG necesita internet (mermaid.ink); genéralo ANTES de la demo:", str(e)[:100])


def consola():
    m = _modelo()
    chat_id = int(os.getenv("CHAT_ID_LOCAL", "0"))
    print(f"Agente LOCAL listo (modelo {m.nombre}, dispositivo {m.dispositivo}, prompt v{PROMPT_VERSION}).")
    print("Sin internet ni nube. /nuevo = conversación nueva, /salir = terminar")
    sesion = 1
    while True:
        try:
            msg = input("\nTú: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not msg:
            continue
        if msg == "/salir":
            break
        if msg == "/nuevo":
            sesion += 1
            print("(conversación nueva)")
            continue
        resp, met = responder_con_metricas(chat_id, msg, sesion)
        print(f"Agente: {resp}")
        print(f"   [latencia {met['ms_total'] / 1000:.1f} s | modelo {met['ms_llm'] / 1000:.1f} s en "
              f"{met['llamadas_llm']} llamadas | {m.dispositivo} | herramienta={met.get('herramienta')}]")


if __name__ == "__main__":
    if "--diagrama" in sys.argv:
        diagrama()
    else:
        consola()
