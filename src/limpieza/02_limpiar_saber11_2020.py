"""Deja el archivo Saber 11° 2020-2 (periodo 20204) en el mismo formato que
data/processed/saber11_resultados_unicos_2019_2022.csv, para poder unirlos.

- Conserva solo los registros con ESTU_ESTADOINVESTIGACION = "PUBLICAR".
- Convierte la fecha de nacimiento de "2003 Mar 03 12:00:00 AM" a "03/03/2003".
  Las fechas imposibles (por ejemplo, año 0001) se convierten igual, sin corregirlas.
- Cambia la coma decimal de ESTU_INSE_INDIVIDUAL por punto.
- Ordena las columnas: primero las 51 de la base de resultados únicos, en su
  mismo orden, y después las 30 que solo trae este archivo.

Uso:
    python src/limpieza/02_limpiar_saber11_2020.py
"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
ENTRADA = RAIZ / "data" / "raw" / "Saber_11°_2020-2_20261013.csv"
REFERENCIA = RAIZ / "data" / "processed" / "saber11_resultados_unicos_2019_2022.csv"
SALIDA = RAIZ / "data" / "processed" / "saber11_2020_2.csv"

MESES = {"Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04", "May": "05", "Jun": "06",
         "Jul": "07", "Aug": "08", "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12"}

d = pd.read_csv(ENTRADA, dtype=str, keep_default_na=False)
leidas = len(d)

d = d[d["ESTU_ESTADOINVESTIGACION"] == "PUBLICAR"]

# Se convierte como texto porque pandas no acepta fechas con año 0001.
partes = d["ESTU_FECHANACIMIENTO"].str.extract(r"^(\d{4}) (\w{3}) (\d{2})")
mes = partes[1].map(MESES)
assert mes[partes[1].notna()].notna().all(), "Hay meses que no se reconocen"
d["ESTU_FECHANACIMIENTO"] = (partes[2] + "/" + mes + "/" + partes[0]).fillna("")

d["ESTU_INSE_INDIVIDUAL"] = d["ESTU_INSE_INDIVIDUAL"].str.replace(",", ".", regex=False)

columnas_base = list(pd.read_csv(REFERENCIA, nrows=0).columns)
faltantes = set(columnas_base) - set(d.columns)
assert not faltantes, f"Faltan columnas de la base: {faltantes}"
d = d[columnas_base + [c for c in d.columns if c not in columnas_base]]

d.to_csv(SALIDA, index=False, encoding="utf-8")
print(f"Leídas: {leidas:,}  Excluidas (no PUBLICAR): {leidas - len(d):,}  Escritas: {len(d):,}")
print(f"Columnas: {d.shape[1]} ({len(columnas_base)} de la base + {d.shape[1] - len(columnas_base)} adicionales)")
print(f"Archivo: {SALIDA} ({SALIDA.stat().st_size / 1e6:,.0f} MB)")
