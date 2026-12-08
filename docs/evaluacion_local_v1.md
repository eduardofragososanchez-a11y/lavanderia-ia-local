# Evaluación del agente local — prompt v1

Modelo: `qwen2.5-1.5b-int4-ov` · dispositivo: `CPU` · fecha: 2026-12-08 12:12 · casos: 13

| Categoría | Métrica | Valor | Criterio |
|---|---|---|---|
| Comportamiento | Herramienta correcta | 11/13 | ≥ 90 % |
| Comportamiento | Cifra correcta en la respuesta | 4/9 | 100 % |
| Comportamiento | JSON válido al primer intento | 13/13 | ≥ 90 % |
| Localidad | Intentos de conexión externa (Python) | 0 | 0 |
| Localidad | Servicios en la nube usados | ninguno | ninguno |
| Localidad | Escucha del servicio | 127.0.0.1 (servidor_local.py) | solo este equipo |
| Hardware | Dispositivo de inferencia | CPU | el declarado en hardware_plan.md |
| Hardware | RAM consumida durante la evaluación | ≈ 2.0 GB | cabe en la RAM libre |
| Hardware | Tamaño del modelo en disco | 0.94 GB | — |
| Runtime | Motor / precisión | OpenVINO GenAI 2026.5.0.0 / INT4 | — |
| Runtime | Latencia mediana por solicitud | 4.7 s | ≤ 10 s |
| Runtime | Latencia p95 | 9.1 s | ≤ 20 s |

## Casos fallidos

| Pregunta | Herramienta esperada | Herramienta elegida | Respuesta |
|---|---|---|---|
| ¿Cuánto cuesta lavar un edredón de plumas? | consultar_precios | consultar_precios | Lo siento, pero como asistente de lavandería, no puedo proporcionar precios específicos para servicios que no están incl |
| ¿Precio de la cobija con borrega? | consultar_precios | consultar_precios | Lo siento, pero parece que no tenemos información sobre precios para cobijas con borregos en nuestra base de datos. Por  |
| ¿Cuánto cobran por un vestido? | consultar_precios | consultar_precios | Por favor, disculpe, pero no tengo información sobre precios específicos para servicios como lavado de vestidos. Los pre |
| Dos almohadas y una chamarra acolchada, ¿cuánto es? | calcular_cotizacion | calcular_cotizacion | No pude resolverlo: 'chamarra_acolchada' puede ser varias prendas; pregunta cuál: Colcha, Chamarra |
| ¿Cuánto sería una cobija con borrega y un tapete de baño? | calcular_cotizacion | calcular_cotizacion | La cobija con borrego y el tapete de baño costarían $60.00. |
| Quiero reservar mañana a las 11 | ninguna | ver_horarios | Reservando la lavandería para mañana a las 11:
- Horario disponible: 11:20
- Horario disponible: 11:55
- Horario disponi |
| Hola, ¿qué servicios tienen? | ninguna | ver_horarios | Hola, soy tu asistente para la lavandería. Hoy tenemos horarios libres desde las 09:00 hasta las 19:30. Por favor, consu |
