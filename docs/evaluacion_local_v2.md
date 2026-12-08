# Evaluación del agente local — prompt v2

Modelo: `qwen2.5-1.5b-int4-ov` · dispositivo: `CPU` · fecha: 2026-12-08 12:42 · casos: 13

| Categoría | Métrica | Valor | Criterio |
|---|---|---|---|
| Comportamiento | Herramienta correcta | 13/13 | ≥ 90 % |
| Comportamiento | Cifra correcta en la respuesta | 9/9 | 100 % |
| Comportamiento | JSON válido al primer intento | 13/13 | ≥ 90 % |
| Localidad | Intentos de conexión externa (Python) | 0 | 0 |
| Localidad | Servicios en la nube usados | ninguno | ninguno |
| Localidad | Escucha del servicio | 127.0.0.1 (servidor_local.py) | solo este equipo |
| Hardware | Dispositivo de inferencia | CPU | el declarado en hardware_plan.md |
| Hardware | RAM consumida durante la evaluación | ≈ 2.1 GB | cabe en la RAM libre |
| Hardware | Tamaño del modelo en disco | 0.94 GB | — |
| Runtime | Motor / precisión | OpenVINO GenAI 2026.5.0.0 / INT4 | — |
| Runtime | Latencia mediana por solicitud | 6.9 s | ≤ 10 s |
| Runtime | Latencia p95 | 11.8 s | ≤ 20 s |

## Casos fallidos

Ninguno.
