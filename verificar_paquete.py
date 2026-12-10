"""Verifica el paquete contra politica.json y calcula sumas SHA-256.

  python verificar_paquete.py             # comprueba la política y escribe SHA256SUMS.txt
  python verificar_paquete.py --comprobar # compara los archivos con SHA256SUMS.txt

Solo usa la biblioteca estándar y git (archivos versionados).
"""
import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

POLITICA = Path("politica.json")
SUMAS = Path("SHA256SUMS.txt")
resultados = []


def chequeo(nombre: str, ok: bool, detalle: str = ""):
    resultados.append((nombre, ok, detalle))


def versionados() -> list[str]:
    salida = subprocess.run(["git", "ls-files"], capture_output=True, text=True, encoding="utf-8")
    if salida.returncode != 0:
        raise SystemExit("Hace falta ejecutarlo dentro del repositorio git.")
    return [x for x in salida.stdout.splitlines() if x.strip()]


def sha256(ruta: str) -> str:
    """SHA-256 del archivo. En los de texto se normaliza CRLF a LF para que el resultado
    no dependa de cómo git convirtió los saltos de línea al clonar en Windows o Linux."""
    datos = Path(ruta).read_bytes()
    if b"\0" not in datos:
        datos = datos.replace(b"\r\n", b"\n")
    return hashlib.sha256(datos).hexdigest()


def literal(archivo: str, nombre: str):
    """Valor literal de una asignación de nivel superior (set, dict, str)."""
    arbol = ast.parse(Path(archivo).read_text(encoding="utf-8"))
    for nodo in arbol.body:
        if isinstance(nodo, ast.Assign) and any(getattr(t, "id", "") == nombre for t in nodo.targets):
            return ast.literal_eval(nodo.value)
    return None


def comprobar_politica():
    pol = json.loads(POLITICA.read_text(encoding="utf-8"))["bloqueado"]
    archivos = versionados()

    # 1. nada bloqueado dentro del repositorio
    prohibidos = []
    for a in archivos:
        if any((a.startswith(p) if p.endswith("/") else a == p) for p in pol["no_versionar"]) \
                or any(a.lower().endswith(e) for e in pol["extensiones_de_modelo_no_versionadas"]) \
                or a.lower().endswith(".jsonl"):
            prohibidos.append(a)
    chequeo("Sin .env, modelos, respaldo ni logs versionados", not prohibidos, ", ".join(prohibidos))

    # 2. .env.example sin valores en las variables sensibles
    llenas = []
    for linea in Path(".env.example").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Z_]+)=(.*)$", linea.strip())
        if m and m.group(1) in pol["valores_vacios_en_env_example"]:
            valor = m.group(2).split("#")[0].strip()
            if valor:
                llenas.append(m.group(1))
    chequeo(".env.example sin llaves ni cadenas de conexión", not llenas, ", ".join(llenas))

    # 3. el servicio escucha por defecto en 127.0.0.1
    m = re.search(r'os\.getenv\("HOST_LOCAL",\s*"([^"]+)"\)', Path("servidor_local.py").read_text(encoding="utf-8"))
    chequeo("Servicio escucha por defecto en " + pol["host_servicio"],
            bool(m) and m.group(1) == pol["host_servicio"], m.group(1) if m else "no se encontró HOST_LOCAL")

    # 4. las herramientas del agente son las permitidas
    codigo = Path("herramientas_local.py").read_text(encoding="utf-8")
    m = re.search(r"FUNCIONES\s*=\s*\{(.*?)\}", codigo, re.S)
    en_codigo = set(re.findall(r'"([a-z_]+)"\s*:', m.group(1))) if m else set()
    extra = en_codigo - set(pol["herramientas_permitidas"])
    chequeo("Herramientas = las permitidas", bool(en_codigo) and not extra,
            "no permitidas: " + ", ".join(sorted(extra)) if extra else "")

    # 5. la auditoría bloquea todos los campos prohibidos
    en_auditoria = literal("auditoria.py", "PROHIBIDOS") or set()
    falta = set(pol["campos_prohibidos_en_logs"]) - set(en_auditoria)
    chequeo("Auditoría bloquea los campos prohibidos", not falta, "faltan: " + ", ".join(sorted(falta)) if falta else "")

    # 6. el chat se guarda solo como huella
    texto = Path("auditoria.py").read_text(encoding="utf-8")
    chequeo("Chat en logs solo como huella", 'huella(v) if k == "chat"' in texto)


def escribir_sumas():
    archivos = [a for a in versionados() if a != SUMAS.name and Path(a).is_file()]
    SUMAS.write_text("".join(f"{sha256(a)}  {a}\n" for a in sorted(archivos)), encoding="utf-8")
    return len(archivos)


def comprobar_sumas() -> bool:
    if not SUMAS.exists():
        print("No existe SHA256SUMS.txt; ejecuta sin argumentos para crearlo.")
        return False
    mal = 0
    for linea in SUMAS.read_text(encoding="utf-8").splitlines():
        esperado, _, archivo = linea.partition("  ")
        if not Path(archivo).is_file() or sha256(archivo) != esperado:
            print(f"DIFIERE  {archivo}")
            mal += 1
    print(f"{'OK' if not mal else 'FALLA'}: {mal} archivo(s) distinto(s) de SHA256SUMS.txt")
    return mal == 0


if __name__ == "__main__":
    if "--comprobar" in sys.argv:
        sys.exit(0 if comprobar_sumas() else 1)
    comprobar_politica()
    for nombre, ok, detalle in resultados:
        print(f"{'OK   ' if ok else 'FALLA'}  {nombre}" + (f"  [{detalle}]" if detalle else ""))
    todo_ok = all(ok for _, ok, _ in resultados)
    if todo_ok:
        print(f"SHA256SUMS.txt escrito con {escribir_sumas()} archivos.")
    sys.exit(0 if todo_ok else 1)
