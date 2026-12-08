"""Herramientas del agente en modo LOCAL (sin internet, sin Supabase).

- consultar_precios  -> precios.csv (precios_local.py)
- calcular_cotizacion -> la misma herramienta propia (cotizacion.py), pero leyendo precios.csv
- ver_horarios       -> respaldo local de reservas (horarios_local.py)
Las reservas NO se crean sin conexión: requieren el modo en línea (Supabase).
"""
import cotizacion
import horarios_local
import precios_local

# calcular_cotizacion lee los precios de Supabase por defecto; aquí se cambia por el CSV
cotizacion._precios_activos = precios_local.filas_activas


def consultar_precios(pregunta="", **_):
    hallados = precios_local.buscar(str(pregunta))
    if "secad" in precios_local.norm(pregunta):  # si piden secado, el precio de secado va primero
        hallados = sorted(hallados, key=lambda x: x.get("servicio") != "secado")
    if not hallados:
        return {"coincidencias": [], "aviso": "No tengo precio de eso en la lista."}
    return {"coincidencias": hallados}


def _resolver_piezas(piezas: str) -> str:
    """Cambia cada nombre por el de la lista de precios si hay UNA sola coincidencia
    (así 'borrego' -> 'Cobija con borrega'). Si hay duda, se deja tal cual para que se pregunte."""
    salida = []
    for parte in [p.strip() for p in piezas.split(",") if p.strip()]:
        nombre, _, cant = parte.partition("=")
        hallados = [h for h in precios_local.buscar(nombre) if h["servicio"] == "lavado"]
        if len(hallados) == 1:
            nombre = hallados[0]["prenda"]
        salida.append(f"{nombre.strip()}={cant.strip() or '1'}")
    return ", ".join(salida)


def calcular_cotizacion(kilos="", piezas="", secado="no", **_):
    piezas = _resolver_piezas(str(piezas).replace("_", " "))  # el modelo a veces escribe chamarra_acolchada
    return cotizacion.calcular_cotizacion(kilos=kilos, piezas=piezas, secado=secado)


def ver_horarios(servicio="lavado", dia="manana", **_):
    if servicio not in ("lavado", "lavado_secado"):
        return {"error": "servicio debe ser 'lavado' o 'lavado_secado'"}
    if dia not in ("manana", "pasado"):
        return {"error": "dia debe ser 'manana' o 'pasado'"}
    try:
        horas = horarios_local.horas_libres(servicio, dia)
    except FileNotFoundError as e:
        return {"error": str(e)}
    return {"dia": dia, "fecha": str(horarios_local.dias()[dia]),
            "horas_libres": horas, "datos_del_respaldo": horarios_local.fecha_respaldo()}


FUNCIONES = {"consultar_precios": consultar_precios,
             "calcular_cotizacion": calcular_cotizacion,
             "ver_horarios": ver_horarios}

# argumentos permitidos por herramienta (todo lo demás que invente el modelo se descarta)
ARGUMENTOS = {"consultar_precios": ("pregunta",),
              "calcular_cotizacion": ("kilos", "piezas", "secado"),
              "ver_horarios": ("servicio", "dia")}
