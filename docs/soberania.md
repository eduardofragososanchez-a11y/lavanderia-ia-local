# Revisión de soberanía y decisión de liberación (modo local)

## 1. Flujo de datos en modo local
| Dato | Dónde vive | Sale del equipo? |
|---|---|---|
| Pregunta del usuario | memoria del proceso | No |
| Precios | `precios.csv` (en el repo) | No |
| Horarios/reservas | `respaldo/*.csv` (copia local, ignorada por git) | No |
| Modelo | `modelos/` (ignorado por git) | No |
| Registro de auditoría | `logs/auditoria.jsonl` (ignorado por git) | No; sin texto de preguntas ni respuestas, el chat va con hash |

## 2. Componentes y licencias (verificar antes de liberar)
| Componente | Uso | Licencia | Estado |
|---|---|---|---|
| Qwen2.5-1.5B-Instruct | modelo | Apache-2.0 (confirmar en su model card) | verificar |
| OpenVINO GenAI / Optimum Intel / NNCF | motor y conversión | Apache-2.0 | verificar en SBOM |
| LangGraph, FastAPI, Uvicorn | orquestación y servicio | MIT | verificar en SBOM |

El SBOM (`sbom.json`, CycloneDX) lista las dependencias instaladas con su versión y licencia.

## 3. Riesgos
| Riesgo | Mitigación |
|---|---|
| Respaldo desactualizado: se ofrecen horas ya ocupadas | La respuesta debe indicar la fecha del respaldo; refrescar con `respaldo_local.py` antes de usar |
| El respaldo contiene datos personales | `respaldo/` en `.gitignore`; no se publica; solo equipo local |
| Modelo pequeño inventa cifras | Herramientas dan los números; en v2 `garantizar_cifras` inserta la cifra real si falta |
| Servicio expuesto a la red | Arranca en 127.0.0.1; con 0.0.0.0 exige `API_KEY_LOCAL` |
| Registros con datos personales | Lista de campos prohibidos y hash del chat (comprobado en pruebas) |

## 4. Decisión de liberación
**Liberar en modo local de solo lectura** (precios, cotizaciones y horarios consultados con el respaldo), con estas condiciones:
1. Respaldo con fecha visible y refrescado antes de cada uso.
2. Servicio solo en 127.0.0.1.
3. SBOM y licencias revisados.
4. Evaluación v2 con ≥ 90 % de herramienta correcta y 100 % de cifras correctas.

**No liberar** reservas sin conexión: requieren la base en línea para evitar dobles reservas.
