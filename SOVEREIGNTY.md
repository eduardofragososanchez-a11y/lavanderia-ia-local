# SOVEREIGNTY — agente local de la lavandería

## 1. Afirmación
Inferencia local y offline-capable. Con el equipo sin red, el modelo, las herramientas y los datos de consulta (`precios.csv`, `respaldo/`) están en disco local y no se llama a servicios en la nube. La preparación inicial sí usa red (sección 3).

Arquitectura: totalmente local en modo de solo lectura. Diagrama: [docs/diagrama_local.png](docs/diagrama_local.png).

## 2. Conteo de componentes
| Grupo | Cantidad | Detalle |
|---|---|---|
| En ejecución, locales | **11 de 11** | modelo `qwen2.5-1.5b-int4-ov`, OpenVINO GenAI, LangGraph (grafo y memoria en proceso), FastAPI/Uvicorn en 127.0.0.1, `consultar_precios`, `calcular_cotizacion`, `ver_horarios`, `precios.csv`, `respaldo/*.csv`, validación de argumentos y de la salida, auditoría |
| Instalados sin usar su función de red | 2 | `openvino-telemetry` (desactivada con `opt_in_out --opt_out`) y `langsmith` (sin variables de rastreo en `.env`) |
| Etapas de preparación con red (una vez) | 4 | descarga del modelo, descarga de *wikitext-2* para la calibración, `pip install`, exportación del respaldo desde Supabase |
| Fuera del modo local (no incluidos) | 6 | Gemini API, Supabase, Telegram, n8n Cloud, Google Calendar, servidor MCP en Render |

## 3. Qué sale del equipo y cuándo
| Momento | Qué sale o entra | Destino |
|---|---|---|
| Conversión del modelo | descarga del modelo y del conjunto de calibración | Hugging Face |
| Instalación | descarga de paquetes | PyPI |
| `respaldo_local.py` | lectura de las tablas de horarios y reservas | Supabase |
| Uso del agente | nada | — |

## 4. Política como configuración
Archivo: [politica.json](politica.json). Lo **bloqueado** lo comprueba `verificar_paquete.py`; lo **ajustable** se cambia en `.env`.

| Bloqueado | Ajustable (`.env`) |
|---|---|
| Servicio en `127.0.0.1` (otra dirección exige `API_KEY_LOCAL`) | `DISPOSITIVO_OV` (CPU; GPU sin probar) |
| 0 conexiones externas desde Python | `PROMPT_VERSION` (1 o 2) |
| Telemetría de OpenVINO desactivada | `PUERTO_LOCAL` |
| Herramientas permitidas: `consultar_precios`, `calcular_cotizacion`, `ver_horarios` | `MODELO_LOCAL_DIR`, `PRECISION_MODELO` |
| Sin reservas sin conexión | `RESPALDO_DIR`, `PRECIOS_CSV` |
| Campos prohibidos en logs: mensaje, texto, respuesta, pregunta, nombre, telefono, args, resultado; el chat solo como huella | `ZONA_HORARIA`, `TRAZA` |
| `.env`, `modelos/`, `respaldo/` y `logs/` fuera del repositorio | |

Las herramientas son una lista fija en `herramientas_local.py`; cada una acepta solo los argumentos declarados (`ARGUMENTOS`) y el resto se descarta. En la versión 2 los argumentos se contrastan además con el mensaje del cliente (`validar_args`).

## 5. Pruebas realizadas
| Prueba | Resultado | Evidencia |
|---|---|---|
| Tarea con el Wi-Fi apagado | $220 y $200 MXN | consola con el icono de red sin conexión |
| Puertos | `127.0.0.1:8000` LISTENING, proceso `python.exe` | `netstat -ano` y `tasklist` |
| Conexiones externas en la evaluación | 2 en v1 (telemetría); 0 al desactivarla y en v2 | `docs/evaluacion_local_v1.md`, `docs/evaluacion_local_v2.md` |
| Bitácora de auditoría | sin texto de preguntas ni respuestas; chat con huella | `python auditoria.py 20` |
| Evaluación antes y después | herramienta 11/13 → 13/13; cifras 4/9 → 9/9; JSON 13/13 | `docs/` |
| SBOM | 82 componentes | `sbom.json` |
| Política y suma de verificación | `python verificar_paquete.py` | `SHA256SUMS.txt` |

## 6. Pruebas no realizadas
- Dispositivo GPU (iGPU) y NPU.
- Más de 13 casos de evaluación.
- Captura de tráfico de red a nivel del sistema operativo (solo se contaron las conexiones desde Python).
- Respaldo con datos sintéticos (el respaldo del equipo proviene de la base real y no se publica).

## 7. Empaquetado y verificación
Empaquetado: repositorio de GitHub (README, `.env.example`, `sbom.json`, sin modelos, `.env`, llaves ni logs).

```
python verificar_paquete.py                 # política + escribe SHA256SUMS.txt
python verificar_paquete.py --comprobar     # compara con SHA256SUMS.txt
git archive --format=zip -o lavanderia-ia-local.zip HEAD
Get-FileHash lavanderia-ia-local.zip -Algorithm SHA256
```

Riesgos y mitigaciones: [docs/soberania.md](docs/soberania.md).

## 8. Decisión de liberación
**Liberar en modo local de solo lectura** (precios, cotizaciones y horarios consultados con el respaldo), con estas condiciones:
1. Respaldo con fecha visible y refrescado antes de cada uso.
2. Servicio solo en `127.0.0.1`.
3. Telemetría de OpenVINO desactivada en cada entorno nuevo.
4. `python verificar_paquete.py` sin fallas.
5. Evaluación v2 con ≥ 90 % de herramienta correcta y 100 % de cifras correctas (13/13 y 9/9).

**No liberar:**
- Reservas sin conexión: requieren la base en línea para evitar dobles reservas.
- Uso con clientes reales hasta ampliar la muestra de evaluación y contar con un respaldo vigente.
