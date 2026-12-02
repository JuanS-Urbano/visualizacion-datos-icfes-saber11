"""Limpia los indicadores del MEN y del DANE y arma FACT_CONTEXTO_DEPARTAMENTAL
(una fila por departamento y año, de 2019 a 2022).

Salidas en data/processed/:
- men_departamento_2019_2022.csv: todos los indicadores del MEN como números.
  Los porcentajes quedan en escala 0 a 100 ("94,01%" pasa a 94.01).
- dane_pobreza_monetaria.csv: incidencia de pobreza monetaria (2021 y 2022;
  el DANE solo la publica para 23 departamentos y Bogotá).
- dane_ipm.csv: incidencia de pobreza multidimensional total, en cabeceras y en
  centros poblados y rural disperso.
- modelo/fact_contexto_departamental.csv: los indicadores del modelo, unidos por
  año y código de departamento.

Requiere haber ejecutado antes 03_dim_departamento.py.

Uso:
    python src/limpieza/04_contexto_departamental.py
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
MEN = RAIZ / "data" / "raw" / "MEN_ESTADISTICAS_EN_EDUCACION_EN_PREESCOLAR,_BÁSICA_Y_MEDIA_POR_DEPARTAMENTO_20261013.csv"
MONETARIA = RAIZ / "data" / "raw" / "anex-PMDepartamental-2024.xlsx"
IPM = RAIZ / "data" / "raw" / "anex-PMultidimensional-Departamental-2025.xlsx"
LIMPIOS = RAIZ / "data" / "processed"
MODELO = LIMPIOS / "modelo"
ANIOS = [2019, 2020, 2021, 2022]


def nombre_columna(nombre):
    sin_tildes = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return sin_tildes.lower()


dim = pd.read_csv(MODELO / "dim_departamento.csv", dtype=str)
cod_por_nombre_dane = dict(zip(dim["nombre_dane"], dim["cod_depto"]))

# --- MEN ---------------------------------------------------------------------
men = pd.read_csv(MEN, dtype=str, keep_default_na=False)
men = men[men["AÑO"].astype(int).isin(ANIOS)].copy()
men.insert(0, "cod_depto", men.pop("CÓDIGO_DEPARTAMENTO").str.zfill(2))
men.insert(0, "anio", men.pop("AÑO").astype(int))
men = men.drop(columns="DEPARTAMENTO")

vacias = [c for c in men.columns if (men[c] == "").all()]
men = men.drop(columns=vacias)
for c in men.columns[2:]:
    texto = men[c].str.replace("%", "", regex=False).str.replace(",", ".", regex=False)
    men[c] = pd.to_numeric(texto, errors="raise")
men.columns = [nombre_columna(c) for c in men.columns]
assert len(men) == 33 * len(ANIOS) and set(men["cod_depto"]) == set(dim["cod_depto"])
men.to_csv(LIMPIOS / "men_departamento_2019_2022.csv", index=False, encoding="utf-8")
print(f"MEN: {len(men)} filas; columnas vacías en 2019-2022 eliminadas: {vacias}")

# --- DANE: pobreza monetaria -------------------------------------------------
# La hoja tiene dos tablas; la primera (incidencia en %) va de la fila de años
# hasta "Total Nacional".
hoja = pd.read_excel(MONETARIA, sheet_name="Pobreza Monetaria Act.Met.", header=None)
fila_anios = hoja.index[hoja[1].astype(str).str.fullmatch(r"20\d\d(\.0)?")][0]
fin = hoja.index[hoja[0].astype(str).str.strip() == "Total Nacional"][0]
tabla = hoja.iloc[fila_anios + 1:fin].set_axis(["nombre_dane"] + [int(a) for a in hoja.iloc[fila_anios, 1:]], axis=1)
monetaria = tabla.melt(id_vars="nombre_dane", var_name="anio", value_name="pobreza_monetaria")
monetaria["nombre_dane"] = monetaria["nombre_dane"].str.strip()
monetaria["cod_depto"] = monetaria["nombre_dane"].map(cod_por_nombre_dane)
assert monetaria["cod_depto"].notna().all(), monetaria[monetaria["cod_depto"].isna()]
monetaria = monetaria[monetaria["anio"].isin(ANIOS)][["anio", "cod_depto", "pobreza_monetaria"]]
monetaria["pobreza_monetaria"] = monetaria["pobreza_monetaria"].astype(float)
monetaria.to_csv(LIMPIOS / "dane_pobreza_monetaria.csv", index=False, encoding="utf-8")
print(f"Pobreza monetaria: {monetaria['cod_depto'].nunique()} departamentos, años {sorted(monetaria['anio'].unique())}")

# --- DANE: pobreza multidimensional -----------------------------------------
# Encabezado en dos filas: año (con notas como "2020**") y zona.
hoja = pd.read_excel(IPM, sheet_name="IPM_Departamentos", header=None)
fila_anios = hoja.index[hoja[0].astype(str).str.strip() == "Departamento"][0]
anios = hoja.iloc[fila_anios, 1:].ffill().astype(str).str.extract(r"(\d{4})")[0].astype(int)
zonas = hoja.iloc[fila_anios + 1, 1:].map({"Total": "ipm_total", "Cabeceras": "ipm_cabeceras"}).fillna("ipm_rural")
datos = hoja.iloc[fila_anios + 2:].dropna(subset=[1])
ipm = datos.set_index(0).iloc[:, :len(anios)]
ipm.columns = pd.MultiIndex.from_arrays([anios.values, zonas.values], names=["anio", "zona"])
ipm = ipm.stack("anio", future_stack=True).reset_index().rename(columns={0: "nombre_dane"})
ipm["cod_depto"] = ipm["nombre_dane"].str.strip().map(cod_por_nombre_dane)
assert ipm["cod_depto"].notna().all() and ipm["cod_depto"].nunique() == 33
ipm = ipm[ipm["anio"].isin(ANIOS)][["anio", "cod_depto", "ipm_total", "ipm_cabeceras", "ipm_rural"]]
ipm[["ipm_total", "ipm_cabeceras", "ipm_rural"]] = ipm[["ipm_total", "ipm_cabeceras", "ipm_rural"]].astype(float)
ipm.to_csv(LIMPIOS / "dane_ipm.csv", index=False, encoding="utf-8")
print(f"IPM: {ipm['cod_depto'].nunique()} departamentos, años {sorted(ipm['anio'].unique())}")

# --- FACT_CONTEXTO_DEPARTAMENTAL --------------------------------------------
indicadores_men = ["cobertura_neta_media", "cobertura_bruta_media", "desercion",
                   "desercion_media", "aprobacion_media", "reprobacion_media"]
contexto = (men[["anio", "cod_depto"] + indicadores_men]
            .merge(monetaria, on=["anio", "cod_depto"], how="left")
            .merge(ipm, on=["anio", "cod_depto"], how="left")
            .sort_values(["anio", "cod_depto"]))
assert len(contexto) == 33 * len(ANIOS)
contexto.to_csv(MODELO / "fact_contexto_departamental.csv", index=False, encoding="utf-8")
print(f"\nContexto departamental: {len(contexto)} filas. Valores nulos por columna:")
print(contexto.isna().sum()[lambda s: s > 0].to_string())
