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
    if not hallados:
        return {"coincidencias": [], "aviso": "No tengo precio de eso en la lista."}
    return {"coincidencias": hallados}


def calcular_cotizacion(kilos="", piezas="", secado="no", **_):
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
