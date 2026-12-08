"""Perfil del equipo: CPU, GPU/NPU, RAM, dispositivos de OpenVINO y plan declarado.

    python perfil_hardware.py

Muestra lo que ESTE equipo realmente tiene, para compararlo con hardware_plan.md.
Sin dependencias extra (usa solo la biblioteca estándar y, si existe, openvino).
"""
import ctypes
import os
import platform
import shutil
import subprocess

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _ejecutar(cmd: list[str]) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=15).stdout.strip()
    except Exception:
        return ""


def memoria() -> dict:
    """RAM total y libre en GB (Windows con ctypes; Linux con /proc/meminfo)."""
    if os.name == "nt":
        class MEM(ctypes.Structure):
            _fields_ = [("largo", ctypes.c_ulong), ("carga", ctypes.c_ulong),
                        ("total", ctypes.c_ulonglong), ("libre", ctypes.c_ulonglong),
                        ("pf_total", ctypes.c_ulonglong), ("pf_libre", ctypes.c_ulonglong),
                        ("v_total", ctypes.c_ulonglong), ("v_libre", ctypes.c_ulonglong),
                        ("ext", ctypes.c_ulonglong)]
        m = MEM()
        m.largo = ctypes.sizeof(MEM)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return {"total_gb": round(m.total / 2**30, 1), "libre_gb": round(m.libre / 2**30, 1)}
    try:
        d = {k: int(v.split()[0]) for k, v in (l.split(":", 1) for l in open("/proc/meminfo"))}
        return {"total_gb": round(d["MemTotal"] / 2**20, 1), "libre_gb": round(d["MemAvailable"] / 2**20, 1)}
    except Exception:
        return {"total_gb": None, "libre_gb": None}


def nombre_cpu() -> str:
    if os.name == "nt":
        n = _ejecutar(["powershell", "-NoProfile", "-Command",
                       "(Get-CimInstance Win32_Processor).Name"])
        if n:
            return n.splitlines()[0].strip()
    return platform.processor() or platform.machine()


def dispositivos_openvino() -> dict:
    try:
        import openvino as ov
        core = ov.Core()
        return {d: core.get_property(d, "FULL_DEVICE_NAME") for d in core.available_devices}
    except Exception as e:
        return {"error": f"openvino no disponible ({str(e)[:60]})"}


def nvidia() -> str:
    if not shutil.which("nvidia-smi"):
        return "no detectada (nvidia-smi no existe)"
    return _ejecutar(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"]) or "sin datos"


def main():
    mem = memoria()
    ov = dispositivos_openvino()
    declarado = os.getenv("DISPOSITIVO_OV", "CPU")
    print("=== Perfil del equipo ===")
    print(f"Sistema:        {platform.system()} {platform.release()} | Python {platform.python_version()}")
    print(f"CPU:            {nombre_cpu()}  ({os.cpu_count()} hilos lógicos)")
    print(f"RAM:            {mem['total_gb']} GB total, {mem['libre_gb']} GB libres ahora")
    print(f"GPU NVIDIA:     {nvidia()}   (OpenVINO la lista; el modelo corre en el dispositivo declarado)")
    print("Dispositivos OpenVINO:")
    for d, n in ov.items():
        print(f"  - {d}: {n}")
    if "error" not in ov:
        print(f"NPU:            {'disponible' if 'NPU' in ov else 'no disponible en este equipo'}")
    print(f"Declarado:      DISPOSITIVO_OV={declarado}  |  arquitectura: totalmente local")
    if "error" not in ov and declarado not in ov and declarado != "AUTO":
        print(f"  ¡OJO! '{declarado}' no está entre los dispositivos de OpenVINO.")


if __name__ == "__main__":
    main()
