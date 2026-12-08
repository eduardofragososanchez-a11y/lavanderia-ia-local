"""Modelo de lenguaje LOCAL con OpenVINO GenAI (sin internet, sin llaves).

Variables de entorno (ver .env.example):
- MODELO_LOCAL_DIR  carpeta del modelo ya convertido (por defecto modelos/qwen2.5-1.5b-int4-ov)
- DISPOSITIVO_OV    CPU (por defecto), GPU o NPU; también AUTO

El prompt se arma aquí en formato ChatML (el de Qwen) y se desactiva la plantilla
automática de OpenVINO para no aplicarla dos veces. Si cambias de familia de modelo,
revisa su plantilla en la model card.
"""
import os
import time
from pathlib import Path


def chatml(mensajes: list[dict]) -> str:
    partes = [f"<|im_start|>{m['role']}\n{m['content']}<|im_end|>\n" for m in mensajes]
    return "".join(partes) + "<|im_start|>assistant\n"


class ModeloLocal:
    def __init__(self, ruta: str | None = None, dispositivo: str | None = None):
        self.ruta = Path(ruta or os.getenv("MODELO_LOCAL_DIR", "modelos/qwen2.5-1.5b-int4-ov"))
        self.dispositivo = dispositivo or os.getenv("DISPOSITIVO_OV", "CPU")
        self.nombre = self.ruta.name
        self._pipe = None
        self.carga_ms = None

    def cargar(self):
        if self._pipe is not None:
            return
        try:
            import openvino_genai as ov
        except ImportError as e:
            raise RuntimeError("Falta openvino-genai: pip install openvino-genai") from e
        if not self.ruta.exists():
            raise RuntimeError(f"No encuentro el modelo en {self.ruta}. "
                               "Conviértelo con optimum-cli (ver README, sección modo local).")
        t0 = time.perf_counter()
        self._pipe = ov.LLMPipeline(str(self.ruta), self.dispositivo)
        self.carga_ms = round((time.perf_counter() - t0) * 1000)

    def _tokens(self, texto: str):
        try:
            ids = self._pipe.get_tokenizer().encode(texto).input_ids
            return int(ids.get_shape()[1])
        except Exception:
            return None

    def generar(self, mensajes: list[dict], max_new_tokens: int = 200) -> dict:
        """Devuelve {"texto", "ms", "tokens"} (greedy: respuestas repetibles)."""
        self.cargar()
        prompt = chatml(mensajes)
        t0 = time.perf_counter()
        try:
            res = self._pipe.generate(prompt, max_new_tokens=max_new_tokens,
                                      do_sample=False, apply_chat_template=False)
        except (TypeError, RuntimeError):  # versiones sin ese parámetro
            res = self._pipe.generate(prompt, max_new_tokens=max_new_tokens, do_sample=False)
        ms = round((time.perf_counter() - t0) * 1000)
        texto = res if isinstance(res, str) else (res.texts[0] if hasattr(res, "texts") else str(res))
        texto = texto.replace("<|im_end|>", "").strip()
        return {"texto": texto, "ms": ms, "tokens": self._tokens(texto)}


class ModeloFalso:
    """Solo para pruebas automáticas: responde con una función que tú das."""
    nombre = "modelo-falso"
    dispositivo = "NINGUNO"
    carga_ms = 0

    def __init__(self, responder):
        self.responder = responder

    def generar(self, mensajes, max_new_tokens=200):
        return {"texto": self.responder(mensajes), "ms": 1, "tokens": None}
