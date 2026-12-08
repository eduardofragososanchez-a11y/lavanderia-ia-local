# Evaluación del agente local — prompt v1 (SIMULADO: solo prueba el cableado)

Modelo: `modelo-falso` · dispositivo: `NINGUNO` · fecha: 2026-12-08 11:32 · casos: 13

| Categoría | Métrica | Valor | Criterio |
|---|---|---|---|
| Comportamiento | Herramienta correcta | 13/13 | ≥ 90 % |
| Comportamiento | Cifra correcta en la respuesta | 9/9 | 100 % |
| Comportamiento | JSON válido al primer intento | 13/13 | ≥ 90 % |
| Localidad | Intentos de conexión externa (Python) | 0 | 0 |
| Localidad | Servicios en la nube usados | ninguno | ninguno |
| Localidad | Escucha del servicio | 127.0.0.1 (servidor_local.py) | solo este equipo |
| Hardware | Dispositivo de inferencia | NINGUNO | el declarado en hardware_plan.md |
| Hardware | RAM consumida durante la evaluación | ≈ 0.3 GB | cabe en la RAM libre |
| Hardware | Tamaño del modelo en disco | n/d | — |
| Runtime | Motor / precisión | OpenVINO GenAI 2026.5.0.0 / INT4 | — |
| Runtime | Latencia mediana por solicitud | 0.0 s | ≤ 10 s |
| Runtime | Latencia p95 | 0.0 s | ≤ 20 s |

## Casos fallidos

Ninguno.
