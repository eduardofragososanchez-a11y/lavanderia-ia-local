# Agente local de la lavandería (sin internet)

Agente que corre **sin internet** con un modelo local en OpenVINO GenAI. Consulta precios, cotizaciones y horarios de una lavandería usando archivos locales.

Solo lectura: no reserva sin conexión (las reservas requieren la base en línea para evitar dobles reservas).

- Plan de hardware: [hardware_plan.md](hardware_plan.md)
- Soberanía y decisión de liberación: [docs/soberania.md](docs/soberania.md)
- SBOM: `sbom.json` (se genera con el último comando de "Uso sin red")

## Archivos principales

| Archivo | Para qué sirve |
|---|---|
| `agente_local.py` | Agente: observar, razonar, ejecutar herramienta, redactar y guardar |
| `llm_local.py` | Modelo local (OpenVINO GenAI) |
| `herramientas_local.py`, `precios_local.py`, `horarios_local.py`, `cotizacion.py` | Herramientas sobre `precios.csv` y el respaldo local |
| `servidor_local.py` | Servicio HTTP solo en `127.0.0.1` |
| `auditoria.py` | Registro de auditoría sin datos personales |
| `perfil_hardware.py` | Perfil del equipo |
| `respaldo_local.py` | Copia de horarios y reservas desde la base en línea a `respaldo/` |
| `evaluar_local.py` | Evaluación antes y después |
| `SOVEREIGNTY.md`, `politica.json` | Decisión de liberación y política (bloqueado / ajustable) |
| `verificar_paquete.py` | Verifica la política y genera `SHA256SUMS.txt` |
## Pasos (con red, una sola vez)

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-local.txt
opt_in_out --opt_out                              # desactiva la telemetría de OpenVINO (obligatorio)
copy .env.example .env                            # edita .env: AUDIT_SALT y DATABASE_URL (solo para el respaldo)
python respaldo_local.py                          # copia a respaldo/ (requiere DATABASE_URL en .env)
python -m venv .venv-convert
.venv-convert\Scripts\activate
pip install "optimum[openvino]" nncf datasets
optimum-cli export openvino --model Qwen/Qwen2.5-1.5B-Instruct --weight-format int4 modelos\qwen2.5-1.5b-int4-ov
deactivate
```

Modelo: https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct · Precisión INT4 (pesos comprimidos con NNCF).

El modelo, el respaldo y los registros no se publican: están en `.gitignore`.

## Uso sin red

```
python perfil_hardware.py
python agente_local.py                    # consola con latencia por solicitud
python servidor_local.py                  # 127.0.0.1:8000
netstat -ano | findstr :8000
python auditoria.py 20                    # últimos eventos
cyclonedx-py environment --of JSON -o sbom.json

python verificar_paquete.py               # política + SHA256SUMS.txt

python verificar_paquete.py               # política + SHA256SUMS.txt
```

## Evaluación (antes y después)

```
python evaluar_local.py 
| `SOVEREIGNTY.md`, `politica.json` | Decisión de liberación y política (bloqueado / ajustable) |
| `verificar_paquete.py` | Verifica la política y genera `SHA256SUMS.txt` |
--simulado       # prueba el cableado, sin modelo
python evaluar_local.py --prompt 1       # antes  -> docs/evaluacion_local_v1.md
python evaluar_local.py --prompt 2       # después -> docs/evaluacion_local_v2.md
```

Las tablas de 4 categorías (comportamiento, localidad, hardware, runtime) y el caso fallido con su ajuste quedan en `docs/`.


