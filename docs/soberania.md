# Revisión de soberanía y decisión de liberación (modo local)

Todo lo de este documento se midió en el equipo donde corre el agente. Las evaluaciones están en `docs/evaluacion_local_v1.md` (antes) y `docs/evaluacion_local_v2.md` (después).

## 1. Flujo de datos en modo local
| Dato | Dónde vive | ¿Sale del equipo? |
|---|---|---|
| Pregunta del usuario | memoria del proceso | No |
| Precios | `precios.csv` (en el repo) | No |
| Horarios y reservas | `respaldo/*.csv` (copia local, ignorada por git) | No |
| Modelo | `modelos/` (ignorado por git) | No |
| Registro de auditoría | `logs/auditoria.jsonl` (ignorado por git) | No; sin texto de preguntas ni respuestas, el chat va con hash y las horas en UTC |

**Lo que sí necesitó internet, una sola vez y antes de desconectar:**
- Descargar el modelo `Qwen/Qwen2.5-1.5B-Instruct` desde Hugging Face.
- Descargar el conjunto de calibración *wikitext-2* durante la cuantización INT4 (opción de `optimum-cli`, entorno `.venv-convert`).
- Instalar paquetes con pip.
- Exportar las tablas de Supabase al respaldo (`respaldo_local.py`).

Después de esos pasos, el agente corre sin red. Se comprobó con el Wi-Fi apagado: respondió $220 (edredón de plumas), $200 (12 kilos con secado) y $45 MXN (secado de toallas).

## 2. Hallazgos de localidad
| Hallazgo | Evidencia | Acción |
|---|---|---|
| **Intentos de conexión externa durante la evaluación v1: 2.** Destinos bloqueados por la evaluación: `142.250.177.14` y `2607:f8b0:4012:81e::200e` | `evaluar_local.py` bloquea y cuenta las conexiones de salida | Se atribuyó a `openvino-telemetry` porque, al desactivarla con `opt_in_out --opt_out`, los intentos bajaron a **0** en la misma evaluación. El paquete es requerido por `openvino`, así que no se desinstala |
| `langsmith` viene instalado (lo trae `langgraph`) | SBOM; el `.env` no tiene variables `LANGSMITH`/`LANGCHAIN`; 0 intentos de conexión en las evaluaciones v2 | Sin esas variables el rastreo no se activa. Se documenta; no se desinstala |
| `cotizacion.py` conserva una ruta de acceso a Supabase (httpx) | En modo local `herramientas_local.py` la reemplaza por la lectura de `precios.csv` | La ruta existe en el código pero no se ejecuta. Si se quiere eliminarla, se puede separar en un módulo aparte |

**Después de recrear el entorno (`.venv`) hay que repetir** `opt_in_out --opt_out`; el README lo incluye como paso obligatorio.

## 3. Componentes y licencias (según `sbom.json`, 82 componentes)
| Componente | Versión | Uso | Licencia |
|---|---|---|---|
| Qwen2.5-1.5B-Instruct | — | modelo | Apache-2.0 (verificado en su [model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct)) |
| openvino / openvino-genai / openvino-tokenizers | 2026.5.0 | motor de inferencia | Apache-2.0 |
| openvino-telemetry | 2026.5.1 | telemetría (desactivada) | Apache-2.0 |
| langgraph | 1.2.25 | orquestación | MIT |
| langchain-core | 1.9.2 | dependencia de langgraph | MIT |
| langsmith | 0.16.9 | dependencia de langgraph (sin uso) | MIT |
| fastapi | 0.165.2 | servicio | MIT |
| uvicorn | 0.56.0 | servidor | BSD-3-Clause |
| psycopg / psycopg-binary | 3.3.9 | exportar el respaldo desde Supabase (`respaldo_local.py`) | **LGPL-3.0-only** |

Nota sobre `psycopg` (LGPL-3.0): se usa como biblioteca instalada con pip, sin modificarla y sin incluir su código en el repo. Es de uso opcional: solo para actualizar el respaldo con red. Si algún día se distribuye el agente empaquetado, hay que revisar las condiciones de la LGPL.

El SBOM describe el entorno donde corre el agente. Incluye `cyclonedx-bom`, que es la herramienta que lo generó (solo desarrollo). El modelo y el entorno de conversión (`.venv-convert`) no están dentro; el modelo se identifica por nombre y precisión: `qwen2.5-1.5b-int4-ov`.

## 4. Riesgos
| Riesgo | Mitigación |
|---|---|
| Respaldo desactualizado: se ofrecen horas ya ocupadas | La respuesta indica la fecha del respaldo; refrescar con `respaldo_local.py` antes de usar |
| El respaldo contiene datos de clientes | `respaldo/` en `.gitignore`; no se publica; solo equipo local |
| El modelo pequeño inventa o altera cifras, monedas y argumentos | Las herramientas dan los números. En v2: `validar_args` contrasta los argumentos con el mensaje del cliente; `garantizar_cifras` sustituye la respuesta si trae un monto ajeno, otra moneda o no trae la cifra real |
| Telemetría o rastreo que salga a internet | `opt_in_out --opt_out`; sin variables de LangSmith; la evaluación cuenta las conexiones (0) |
| Servicio expuesto a la red | Escucha solo en `127.0.0.1:8000` (comprobado con `netstat`); con `0.0.0.0` exige `API_KEY_LOCAL` |
| Registros con datos personales | Sin texto de preguntas ni respuestas; chat con hash (revisado en `python auditoria.py 20`) |
| Muestra de evaluación pequeña | Son 13 casos y los ajustes de la v2 salieron de los casos que fallaron en la v1; ampliar la muestra antes de un uso real |

## 5. Resultados de la evaluación (antes y después)
| Métrica | v1 (antes) | v2 (después) | Criterio |
|---|---|---|---|
| Herramienta correcta | 11/13 | 13/13 | ≥ 90 % |
| Cifra correcta | 4/9 | 9/9 | 100 % |
| JSON válido al primer intento | 13/13 | 13/13 | ≥ 90 % |
| Intentos de conexión externa | 2 (telemetría) → 0 al desactivarla | 0 | 0 |
| Latencia mediana | 4.7 s | 7.1 s | ≤ 10 s |
| Latencia p95 | 9.1 s | 11.7 s | ≤ 20 s |

La latencia subió porque el prompt v2 es más largo. La mejora vino sobre todo de validaciones en código y no del prompt: con un modelo de 1.5B hay que validar lo que genera.

## 6. Decisión de liberación
**Liberar en modo local de solo lectura** (precios, cotizaciones y horarios consultados con el respaldo), con estas condiciones:
1. Respaldo con fecha visible y refrescado antes de cada uso.
2. Servicio solo en `127.0.0.1`.
3. Telemetría de OpenVINO desactivada en cada entorno nuevo.
4. SBOM y licencias revisados (hecho; ver sección 3).
5. Evaluación v2 con ≥ 90 % de herramienta correcta y 100 % de cifras correctas (cumplida: 13/13 y 9/9).
6. Ampliar la muestra de evaluación antes de un uso real con clientes.

**No liberar** reservas sin conexión: requieren la base en línea para evitar dobles reservas.
