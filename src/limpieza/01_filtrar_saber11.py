"""Filtra la base de resultados únicos Saber 11 a los periodos 2019 en adelante
y elimina los registros duplicados.

Conserva todas las columnas y todos los registros de esos periodos (incluido el
calendario B y los estados de investigación distintos de PUBLICAR), para que el
archivo de salida pueda reemplazar al original sin perder información.

El original (3,7 GB) se eliminó después de verificar la salida. Para volver a
ejecutar este script hay que descargarlo de nuevo desde
https://www.datos.gov.co/Educaci-n/Resultados-nicos-Saber-11/kgxf-xxbe

Uso:
    python src/limpieza/01_filtrar_saber11.py
"""
import collections
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
ENTRADA = RAIZ / "data" / "raw" / "Resultados_únicos_Saber_11_20261012.csv"
SALIDA = RAIZ / "data" / "processed" / "saber11_resultados_unicos_2019_2022.csv"
ANIO_MINIMO = "2019"

SALIDA.parent.mkdir(exist_ok=True)

vistos = set()
leidas = collections.Counter()
escritas = collections.Counter()
primero = True

for bloque in pd.read_csv(ENTRADA, dtype=str, keep_default_na=False, chunksize=500_000):
    bloque = bloque[bloque["PERIODO"].str[:4] >= ANIO_MINIMO]
    if bloque.empty:
        continue
    leidas.update(bloque["PERIODO"].value_counts().to_dict())

    # Los duplicados son filas idénticas, así que basta con el consecutivo del examen.
    bloque = bloque.drop_duplicates("ESTU_CONSECUTIVO")
    bloque = bloque[~bloque["ESTU_CONSECUTIVO"].isin(vistos)]
    vistos.update(bloque["ESTU_CONSECUTIVO"])
    escritas.update(bloque["PERIODO"].value_counts().to_dict())

    bloque.to_csv(SALIDA, mode="w" if primero else "a", header=primero, index=False, encoding="utf-8")
    primero = False

print(f"{'PERIODO':<8}{'leídas':>12}{'escritas':>12}{'duplicadas':>12}")
for periodo in sorted(leidas):
    print(f"{periodo:<8}{leidas[periodo]:>12,}{escritas[periodo]:>12,}{leidas[periodo] - escritas[periodo]:>12,}")
print(f"{'TOTAL':<8}{sum(leidas.values()):>12,}{sum(escritas.values()):>12,}{sum(leidas.values()) - sum(escritas.values()):>12,}")
print(f"\nArchivo: {SALIDA} ({SALIDA.stat().st_size / 1e6:,.0f} MB)")
