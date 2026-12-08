# hardware_plan — plan de hardware del agente local

## 1. Equipo (medido, no supuesto)
| Recurso | Valor | Fuente |
|---|---|---|
| CPU | Intel Core 5 210H (8 núcleos, 12 hilos) | Administrador de tareas / `python perfil_hardware.py` |
| RAM | 15.6 GB (≈ 87 % en uso con apps abiertas) | idem |
| GPU integrada | Intel (iGPU) | idem |
| GPU dedicada | NVIDIA RTX 3050 6 GB (OpenVINO la lista como GPU.1; no se usa, el modelo corre en CPU) | idem |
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
> Con el equipo sin red (Wi-Fi apagado), el agente local procesa cada solicitud completamente en este equipo: el modelo, las herramientas y los datos (`precios.csv` y `respaldo/`) están en disco local; no se llama a Gemini, Supabase, Telegram, LangSmith ni Google. El servicio escucha solo en `127.0.0.1`. Quedan fuera del modo local, y son en línea: las reservas, los recordatorios, Google Calendar y la actualización del respaldo (que se hace con red, una vez, antes de desconectar).

## 4. Asignación de dispositivos
| Tarea | Dispositivo | Motivo |
|---|---|---|
| Inferencia del LLM | **CPU** (`DISPOSITIVO_OV=CPU`) | Más estable; 12 hilos bastan para un modelo de 1.5B en INT4 |
| Alternativa a probar | iGPU Intel (`DISPOSITIVO_OV=GPU`) | Puede bajar la latencia; comparar con `evaluar_local.py` |
| NVIDIA | no usada | OpenVINO no la soporta |
| NPU | no existe | — |

## 5. Presupuesto de memoria
Modelo Qwen2.5-1.5B-Instruct INT4 ≈ 1 GB en disco y ≈ 1.5–2 GB en RAM al cargarlo. Con 15.6 GB totales hay margen, pero **cierra navegador y apps pesadas** antes de medir (estaba al 87 %).

## 6. Puertos
| Puerto | Dirección | Visible desde |
|---|---|---|
| 8000 | 127.0.0.1 | solo este equipo |

Verificación: `netstat -ano | findstr :8000` debe mostrar `127.0.0.1:8000`, nunca `0.0.0.0:8000`.
