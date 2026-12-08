"""Respaldo local de las tablas de Supabase en archivos CSV (carpeta respaldo/).

Sirve para trabajar sin internet con datos reales de prueba. Usa DATABASE_URL del
entorno (.env). NO se sube a GitHub: la carpeta respaldo/ está en .gitignore porque
contiene datos de clientes.

Uso:  python respaldo_local.py
"""
import csv
import os
from datetime import datetime
from pathlib import Path

import psycopg
from dotenv import load_dotenv

load_dotenv()

SALIDA = Path("respaldo")
EXCLUIR_PREFIJOS = ("checkpoint", "store", "langgraph")  # memoria interna del agente


def main():
    SALIDA.mkdir(exist_ok=True)
    resumen = []
    with psycopg.connect(os.environ["DATABASE_URL"]) as con, con.cursor() as cur:
        cur.execute("""select table_name from information_schema.tables
                       where table_schema = 'public' and table_type = 'BASE TABLE'
                       order by table_name""")
        tablas = [t for (t,) in cur.fetchall() if not t.startswith(EXCLUIR_PREFIJOS)]
        for tabla in tablas:
            # se omiten columnas de tipo vector (embeddings): ocupan mucho y no se usan offline
            cur.execute("""select column_name from information_schema.columns
                           where table_schema = 'public' and table_name = %s
                             and udt_name <> 'vector' order by ordinal_position""", (tabla,))
            cols = [c for (c,) in cur.fetchall()]
            lista = ", ".join(f'"{c}"' for c in cols)
            cur.execute(f'select {lista} from public."{tabla}"')
            filas = cur.fetchall()
            with open(SALIDA / f"{tabla}.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(cols)
                w.writerows(filas)
            resumen.append((tabla, len(filas)))
    print(f"Respaldo {datetime.now():%Y-%m-%d %H:%M} en {SALIDA}/")
    for tabla, n in resumen:
        print(f"  {tabla}: {n} filas")


if __name__ == "__main__":
    main()
