"""Une en un solo archivo los resultados Saber 11 de los años de análisis
(2019, 2020 y 2022), calendario A del segundo semestre.

- 2019 (20194) y 2022 (20224) salen de saber11_resultados_unicos_2019_2022.csv.
- 2020 (20204) sale de saber11_2020_2.csv.
- 2021 no está: el periodo 20214 no se publica en los datos abiertos.

Se conservan solo los registros con ESTU_ESTADOINVESTIGACION = "PUBLICAR" y
con tipo de colegio (COLE_NATURALEZA). En 2022 hay un estudiante privado de la
libertad que presentó la prueba sin colegio; no pertenece a ningún tipo de
colegio, así que queda fuera. Los colegios de calendario B u "OTRO" que
presentaron la prueba en estos periodos sí se conservan.

Se conservan las 51 columnas comunes. Las 30 columnas que solo trae el archivo de 2020
(niveles y percentiles por área, índice socioeconómico, etc.) se dejan fuera
para que los tres años sean comparables; siguen disponibles en
saber11_2020_2.csv.

Requiere haber ejecutado antes 01_filtrar_saber11.py y 02_limpiar_saber11_2020.py.

Uso:
    python src/limpieza/05_unir_saber11.py
"""
import collections
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
LIMPIOS = RAIZ / "data" / "processed"
FUENTES = [
    (LIMPIOS / "saber11_resultados_unicos_2019_2022.csv", {"20194", "20224"}),
    (LIMPIOS / "saber11_2020_2.csv", {"20204"}),
]
SALIDA = LIMPIOS / "saber11_2019_2020_2022.csv"

columnas = list(pd.read_csv(FUENTES[0][0], nrows=0).columns)

vistos = set()
escritas = collections.Counter()
excluidas = collections.Counter()
primero = True

for archivo, periodos in FUENTES:
    for bloque in pd.read_csv(archivo, dtype=str, keep_default_na=False, usecols=columnas, chunksize=500_000):
        bloque = bloque[bloque["PERIODO"].isin(periodos)][columnas]
        excluir = (bloque["ESTU_ESTADOINVESTIGACION"] != "PUBLICAR") | (bloque["COLE_NATURALEZA"] == "")
        excluidas.update(bloque.loc[excluir, "PERIODO"].value_counts().to_dict())
        bloque = bloque[~excluir]

        repetidos = bloque["ESTU_CONSECUTIVO"].isin(vistos) | bloque["ESTU_CONSECUTIVO"].duplicated()
        assert not repetidos.any(), f"Hay estudiantes repetidos en {archivo.name}"
        vistos.update(bloque["ESTU_CONSECUTIVO"])
        escritas.update(bloque["PERIODO"].value_counts().to_dict())

        bloque.to_csv(SALIDA, mode="w" if primero else "a", header=primero, index=False, encoding="utf-8")
        primero = False

print(f"{'PERIODO':<8}{'escritas':>12}{'excluidas':>12}")
for periodo in sorted(escritas):
    print(f"{periodo:<8}{escritas[periodo]:>12,}{excluidas[periodo]:>12,}")
print(f"{'TOTAL':<8}{sum(escritas.values()):>12,}{sum(excluidas.values()):>12,}")
print(f"\nColumnas: {len(columnas)}")
print(f"Archivo: {SALIDA} ({SALIDA.stat().st_size / 1e6:,.0f} MB)")
