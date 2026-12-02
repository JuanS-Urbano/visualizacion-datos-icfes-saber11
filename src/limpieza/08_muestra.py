"""Genera una muestra pequeña de ejemplo (data/sample/saber11_muestra.csv) a partir
de data/processed/saber11_2019_2020_2022.csv, para que se pueda ver la estructura
de los datos sin descargar los microdatos completos.

- 2.000 estudiantes elegidos al azar (semilla fija: la muestra siempre es la misma).
- Se quitan las columnas que identifican al estudiante o al colegio: código del
  examen, fecha de nacimiento, nombres y códigos del colegio y de la sede, y
  municipio de residencia y de presentación de la prueba.
- Los valores se conservan tal como vienen en la base del ICFES.

La muestra sirve para explorar los datos; los resultados del proyecto se
calculan con la base completa.

Uso:
    python src/limpieza/08_muestra.py
"""
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
ENTRADA = RAIZ / "data" / "processed" / "saber11_2019_2020_2022.csv"
SALIDA = RAIZ / "data" / "sample" / "saber11_muestra.csv"
TAMANO = 2_000
SEMILLA = 42
TOTAL_FILAS = 1_583_147   # filas de la base completa (ver 05_unir_saber11.py)

COLUMNAS_IDENTIFICADORAS = [
    "ESTU_CONSECUTIVO", "ESTU_FECHANACIMIENTO",
    "COLE_CODIGO_ICFES", "COLE_COD_DANE_ESTABLECIMIENTO", "COLE_COD_DANE_SEDE",
    "COLE_NOMBRE_ESTABLECIMIENTO", "COLE_NOMBRE_SEDE",
    "ESTU_COD_RESIDE_MCPIO", "ESTU_MCPIO_RESIDE",
    "ESTU_COD_MCPIO_PRESENTACION", "ESTU_MCPIO_PRESENTACION",
]

# Se toma un poco más de la fracción necesaria en cada bloque y al final se deja el tamaño exacto.
fraccion = 1.2 * TAMANO / TOTAL_FILAS
columnas = [c for c in pd.read_csv(ENTRADA, nrows=0).columns if c not in COLUMNAS_IDENTIFICADORAS]
partes = [bloque.sample(frac=fraccion, random_state=SEMILLA + i)
          for i, bloque in enumerate(pd.read_csv(ENTRADA, dtype=str, keep_default_na=False,
                                                 usecols=columnas, chunksize=200_000))]
muestra = pd.concat(partes).sample(n=TAMANO, random_state=SEMILLA)[columnas].sort_values("PERIODO")

SALIDA.parent.mkdir(parents=True, exist_ok=True)
muestra.to_csv(SALIDA, index=False, encoding="utf-8")
print(f"Muestra: {len(muestra):,} filas, {len(columnas)} columnas "
      f"({len(COLUMNAS_IDENTIFICADORAS)} identificadoras excluidas)")
print(muestra["PERIODO"].value_counts().sort_index().to_string())
print(f"Archivo: {SALIDA.relative_to(RAIZ)} ({SALIDA.stat().st_size / 1e3:,.0f} KB)")
