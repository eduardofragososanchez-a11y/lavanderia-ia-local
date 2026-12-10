# hardware_plan — plan de hardware del agente local

## 1. Equipo (medido, no supuesto)
| Recurso | Valor | Fuente |
|---|---|---|
| CPU | Intel Core 5 210H (8 núcleos, 12 hilos) | Administrador de tareas / `python perfil_hardware.py` |
| RAM | 15.6 GB (≈ 87 % en uso con apps abiertas) | idem |
| GPU integrada | Intel (iGPU) | idem |
| GPU dedicada | NVIDIA RTX 3050 6 GB (OpenVINO la lista como `GPU.1`; no se usa, el modelo corre en CPU) | idem |
| NPU | no disponible | `perfil_hardware.py` |

## 2. Arquitectura declarada: TOTALMENTE LOCAL
Un solo equipo, un solo proceso de Python, sin servicios en la nube:

```
pregunta ─► agente_local.py (LangGraph) ─► llm_local.py (OpenVINO GenAI, modelo INT4)
                 │                              └─ dispositivo: CPU
                 ├─ precios_local.py  ─► precios.csv
                 ├─ horarios_local.py ─► respaldo/*.csv  (copia de Supabase)
                 └─ auditoria.py      ─► logs/auditoria.jsonl (sin datos personales)
servidor_local.py (FastAPI) escucha en 127.0.0.1:8000
```

## 3. Afirmación de localidad
> Con el equipo sin red (Wi-Fi apagado), el agente local procesa cada solicitud completamente en este equipo: el modelo, las herramientas y los datos (`precios.csv` y `respaldo/`) están en disco local; no se llama a Gemini, Supabase, Telegram, LangSmith ni Google. El servicio escucha solo en `127.0.0.1`. En la evaluación, los intentos de conexión externa desde Python fueron 0 (con la telemetría de OpenVINO desactivada; ver `docs/soberania.md`). Quedan fuera del modo local, y son en línea: las reservas, los recordatorios, Google Calendar y la actualización del respaldo (que se hace con red, antes de desconectar).

## 4. Asignación de dispositivos
| Tarea | Dispositivo | Motivo |
|---|---|---|
| Inferencia del LLM | **CPU** (`DISPOSITIVO_OV=CPU`) | Más estable; 12 hilos bastan para un modelo de 1.5B en INT4 |
| Alternativa | iGPU Intel (`DISPOSITIVO_OV=GPU`) | **No se probó**; podría bajar la latencia y se compararía con `evaluar_local.py` |
| NVIDIA | no usada | OpenVINO la lista como `GPU.1`, pero el modelo se ejecuta en CPU por decisión declarada |
| NPU | no existe | — |

## 5. Presupuesto de memoria (medido)
| Concepto | Valor |
|---|---|
| Modelo Qwen2.5-1.5B-Instruct INT4 en disco | 0.94 GB |
| RAM consumida durante la evaluación | ≈ 2.1 GB |
| RAM total del equipo | 15.6 GB |
Hay margen, pero conviene cerrar navegador y apps pesadas antes de medir.

## 6. Rendimiento medido (evaluación v2, 13 solicitudes)
| Métrica | Valor | Criterio |
|---|---|---|
| Latencia mediana | 7.1 s | ≤ 10 s |
| Latencia p95 | 11.7 s | ≤ 20 s |
La primera solicitud tarda más porque incluye la carga del modelo (14.6 s en la prueba sin red).

## 7. Puertos
| Puerto | Dirección | Visible desde |
|---|---|---|
| 8000 | 127.0.0.1 | solo este equipo |

Verificación hecha: `netstat -ano | findstr :8000` mostró `TCP 127.0.0.1:8000 0.0.0.0:0 LISTENING 10828`, y `tasklist /FI "PID eq 10828"` confirmó que el proceso era `python.exe`. Nunca debe aparecer `0.0.0.0:8000`.

## 8. Modelo, precisión y compresión
| Elemento | Valor |
|---|---|
| Modelo | [Qwen/Qwen2.5-1.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) (licencia Apache-2.0 según su model card) |
| Tarea del modelo | elegir una herramienta y sus argumentos en JSON, y redactar una respuesta breve con los datos de la herramienta |
| Precisión | INT4 con AWQ, grupo de 128; 76 % de las capas en int4_asym y 24 % en int8_asym (reporte de `optimum-cli`) |
| Calibración | conjunto *wikitext-2*, descargado una vez durante la conversión |
| Comando de conversión | `optimum-cli export openvino --model Qwen/Qwen2.5-1.5B-Instruct --weight-format int4 modelos\qwen2.5-1.5b-int4-ov` |
| Tamaño antes (caché de Hugging Face) | 2.89 GiB |
| Tamaño después (`modelos\qwen2.5-1.5b-int4-ov`) | 0.94 GiB |
| Reducción | ≈ 67 % (3.1 veces menos) |

Ambos tamaños se midieron con la misma unidad (2³⁰ bytes).

## 9. Runtime: OpenVINO GenAI incrustado u OVMS
| Criterio | OpenVINO GenAI (elegido) | OpenVINO Model Server (OVMS) |
|---|---|---|
| Forma de carga | biblioteca dentro del proceso de Python | proceso servidor aparte |
| Puertos adicionales | ninguno (solo el 8000 del servicio local) | uno o más (gRPC/REST) |
| Procesos | 1 | 2 (agente y servidor de modelos) |
| Uso típico | un agente que carga su propio modelo | varios clientes o varios modelos compartidos |

Se usa GenAI porque el agente es un solo proceso con un solo modelo y no requiere exponer un puerto adicional para la inferencia.

## 10. Opción en la nube si la memoria no alcanzara
Si la RAM libre fuera menor que la consumida en la evaluación (≈ 2.1 GB), el mismo sistema puede operar en su modo en línea (repositorio [lavanderia-ia](https://github.com/eduardofragososanchez-a11y/lavanderia-ia): Gemini API, Supabase, n8n y Telegram). En ese modo las preguntas salen del equipo hacia esos servicios.
