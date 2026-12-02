"""Arma las tablas del modelo dimensional (sección 6 del documento) a partir de
data/processed/saber11_2019_2020_2022.csv.

Los valores se conservan tal como vienen en la base del ICFES (por ejemplo,
"OFICIAL", "URBANO", "Si", "Estrato 2"); los campos vacíos quedan vacíos.

Salidas en data/processed/modelo/:
- dim_anio.csv: 2019 a 2022. Incluye 2021, que no tiene resultados de Saber 11
  pero sí contexto departamental.
- dim_municipio.csv: municipios donde están los colegios.
- dim_colegio.csv: una fila por colegio (código ICFES) y año, porque algunos
  colegios cambian de tipo o de zona entre años. id_colegio = "año-código".
- dim_hogar.csv: combinaciones de estrato, educación de la madre y del padre,
  computador e internet que aparecen en la base.
- dim_area.csv: las cinco áreas y una fila para el puntaje global (la usa
  agg_brecha).
- dim_nivel_desempeno.csv: rangos de puntaje de cada nivel. Son los mínimos y
  máximos que trae la base Saber 11° 2020-2 para cada nivel publicado; las
  verificaciones del final comprueban que reproducen los niveles del ICFES.
- fact_resultado_global.csv: una fila por estudiante.
- fact_resultado_area.csv: una fila por estudiante y área. Los puntajes vacíos
  (solo ocurre en inglés) no generan fila: se ignoran, no cuentan como cero.
- agg_brecha.csv: brecha (promedio no oficial menos promedio oficial) por año,
  departamento, zona (URBANO, RURAL y TOTAL) y área (incluido el global).

Requiere haber ejecutado antes 02_limpiar_saber11_2020.py, 03_dim_departamento.py
y 05_unir_saber11.py.

Uso:
    python src/limpieza/06_tablas_modelo.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
LIMPIOS = RAIZ / "data" / "processed"
MODELO = LIMPIOS / "modelo"
ENTRADA = LIMPIOS / "saber11_2019_2020_2022.csv"
SABER_2020 = LIMPIOS / "saber11_2020_2.csv"
ANIOS = [2019, 2020, 2021, 2022]

# id_area, nombre, columna de puntaje, columna de nivel en la base 2020-2, puntaje máximo
AREAS = [
    (1, "Lectura crítica", "PUNT_LECTURA_CRITICA", "DESEMP_LECTURA_CRITICA", 100),
    (2, "Matemáticas", "PUNT_MATEMATICAS", "DESEMP_MATEMATICAS", 100),
    (3, "Sociales y ciudadanas", "PUNT_SOCIALES_CIUDADANAS", "DESEMP_SOCIALES_CIUDADANAS", 100),
    (4, "Ciencias naturales", "PUNT_C_NATURALES", "DESEMP_C_NATURALES", 100),
    (5, "Inglés", "PUNT_INGLES", "DESEMP_INGLES", 100),
    (6, "Global", "PUNT_GLOBAL", None, 500),
]
ID_GLOBAL = 6
# Nivel bajo, según la definición de la sección 6.5 del documento.
NIVEL_BAJO = {"1", "A-"}

COLUMNAS_HOGAR = {
    "FAMI_ESTRATOVIVIENDA": "estrato",
    "FAMI_EDUCACIONMADRE": "educacion_madre",
    "FAMI_EDUCACIONPADRE": "educacion_padre",
    "FAMI_TIENECOMPUTADOR": "tiene_computador",
    "FAMI_TIENEINTERNET": "tiene_internet",
}
COLUMNAS_COLEGIO = {
    "COLE_CODIGO_ICFES": "codigo_icfes",
    "COLE_COD_DANE_SEDE": "cod_dane_sede",
    "COLE_COD_DANE_ESTABLECIMIENTO": "cod_dane_establecimiento",
    "COLE_NOMBRE_ESTABLECIMIENTO": "nombre_establecimiento",
    "COLE_NATURALEZA": "naturaleza",
    "COLE_AREA_UBICACION": "zona",
    "COLE_CALENDARIO": "calendario",
    "COLE_CARACTER": "caracter",
    "COLE_JORNADA": "jornada",
    "COLE_BILINGUE": "bilingue",
    "COLE_COD_MCPIO_UBICACION": "cod_mpio",
}


def guardar(tabla, nombre):
    tabla.to_csv(MODELO / f"{nombre}.csv", index=False, encoding="utf-8")
    print(f"{nombre:<24}{len(tabla):>12,} filas")


MODELO.mkdir(exist_ok=True)
d = pd.read_csv(ENTRADA, dtype=str, keep_default_na=False,
                usecols=["PERIODO", "ESTU_CONSECUTIVO", "COLE_MCPIO_UBICACION", "COLE_COD_DEPTO_UBICACION",
                         *COLUMNAS_COLEGIO, *COLUMNAS_HOGAR, *[a[2] for a in AREAS]])
d["anio"] = d["PERIODO"].str[:4].astype(int)
d["id_colegio"] = d["anio"].astype(str) + "-" + d["COLE_CODIGO_ICFES"]

# --- DIM_ANIO -----------------------------------------------------------------
# Atributos definidos en la sección 6: años de pandemia (2.3) y años con pobreza
# monetaria publicada por el DANE (desde 2021).
dim_anio = pd.DataFrame({"anio": ANIOS})
dim_anio["es_pandemia"] = dim_anio["anio"].isin([2020, 2021])
dim_anio["tiene_pobreza_monetaria"] = dim_anio["anio"] >= 2021
guardar(dim_anio, "dim_anio")

# --- DIM_MUNICIPIO ------------------------------------------------------------
dim_departamento = pd.read_csv(MODELO / "dim_departamento.csv", dtype=str)
dim_municipio = (d[["COLE_COD_MCPIO_UBICACION", "COLE_MCPIO_UBICACION", "COLE_COD_DEPTO_UBICACION"]]
                 .drop_duplicates()
                 .set_axis(["cod_mpio", "nombre_municipio", "cod_depto"], axis=1)
                 .sort_values("cod_mpio"))
assert dim_municipio["cod_mpio"].is_unique, "Hay municipios con más de un nombre"
assert dim_municipio["cod_depto"].isin(dim_departamento["cod_depto"]).all()
guardar(dim_municipio, "dim_municipio")

# --- DIM_COLEGIO --------------------------------------------------------------
dim_colegio = d[["id_colegio", "anio", *COLUMNAS_COLEGIO]].drop_duplicates().rename(columns=COLUMNAS_COLEGIO)
assert dim_colegio["id_colegio"].is_unique, "Un colegio tiene datos distintos dentro del mismo año"
guardar(dim_colegio.sort_values("id_colegio"), "dim_colegio")

# --- DIM_HOGAR ----------------------------------------------------------------
d = d.rename(columns=COLUMNAS_HOGAR)
dim_hogar = d[list(COLUMNAS_HOGAR.values())].drop_duplicates().sort_values(list(COLUMNAS_HOGAR.values())).reset_index(drop=True)
dim_hogar.insert(0, "id_hogar", dim_hogar.index + 1)
guardar(dim_hogar, "dim_hogar")
d = d.merge(dim_hogar, on=list(COLUMNAS_HOGAR.values()), how="left")
assert d["id_hogar"].notna().all()

# --- DIM_AREA -----------------------------------------------------------------
dim_area = pd.DataFrame([(a[0], a[1], a[2], a[4]) for a in AREAS],
                        columns=["id_area", "nombre_area", "columna_origen", "puntaje_maximo"])
guardar(dim_area, "dim_area")

# --- DIM_NIVEL_DESEMPENO ------------------------------------------------------
# Rangos tomados de la base 2020-2, que trae el nivel publicado de cada área.
saber_2020 = pd.read_csv(SABER_2020, dtype=str, keep_default_na=False,
                         usecols=["ESTU_CONSECUTIVO", *[c for a in AREAS[:-1] for c in a[2:4]]])
filas = []
for id_area, _, puntaje, desemp, _ in AREAS[:-1]:
    x = saber_2020[saber_2020[puntaje] != ""]
    rangos = x[puntaje].astype(int).groupby(x[desemp]).agg(["min", "max"]).sort_values("min")
    assert (rangos["min"].values[1:] == rangos["max"].values[:-1] + 1).all(), f"Rangos de {desemp} con huecos o cruces"
    for nivel, r in rangos.iterrows():
        filas.append((id_area, nivel, r["min"], r["max"], nivel in NIVEL_BAJO))
dim_nivel = pd.DataFrame(filas, columns=["id_area", "nivel", "puntaje_min", "puntaje_max", "es_nivel_bajo"])
dim_nivel.insert(0, "id_nivel", dim_nivel.index + 1)
guardar(dim_nivel, "dim_nivel_desempeno")

# --- FACT_RESULTADO_GLOBAL ----------------------------------------------------
fact_global = d[["ESTU_CONSECUTIVO", "anio", "id_colegio", "id_hogar", "PERIODO", "PUNT_GLOBAL"]].copy()
fact_global.columns = ["estu_consecutivo", "anio", "id_colegio", "id_hogar", "periodo", "puntaje_global"]
fact_global["puntaje_global"] = fact_global["puntaje_global"].astype(int)
guardar(fact_global, "fact_resultado_global")

# --- FACT_RESULTADO_AREA ------------------------------------------------------
partes = []
for id_area, _, columna, _, _ in AREAS[:-1]:
    parte = d[["ESTU_CONSECUTIVO", "anio", "id_colegio", "id_hogar", columna]].rename(columns={columna: "puntaje"})
    parte = parte[parte["puntaje"] != ""]
    parte.insert(1, "id_area", id_area)
    partes.append(parte)
fact_area = pd.concat(partes, ignore_index=True).rename(columns={"ESTU_CONSECUTIVO": "estu_consecutivo"})
fact_area["puntaje"] = fact_area["puntaje"].astype(int)

fact_area["id_nivel"] = 0
for id_area, niveles in dim_nivel.groupby("id_area"):
    en_area = fact_area["id_area"] == id_area
    posicion = np.searchsorted(niveles["puntaje_max"].values, fact_area.loc[en_area, "puntaje"].values)
    fact_area.loc[en_area, "id_nivel"] = niveles["id_nivel"].values[posicion]
fact_area["es_nivel_bajo"] = fact_area["id_nivel"].map(dim_nivel.set_index("id_nivel")["es_nivel_bajo"])
fact_area = fact_area[["estu_consecutivo", "id_area", "anio", "id_colegio", "id_hogar", "id_nivel", "puntaje", "es_nivel_bajo"]]
guardar(fact_area, "fact_resultado_area")

# --- AGG_BRECHA ---------------------------------------------------------------
colegio = dim_colegio.merge(dim_municipio[["cod_mpio", "cod_depto"]], on="cod_mpio")[["id_colegio", "naturaleza", "zona", "cod_depto"]]
resultados = pd.concat([
    fact_area[["anio", "id_colegio", "id_area", "puntaje", "es_nivel_bajo"]],
    fact_global.assign(id_area=ID_GLOBAL, es_nivel_bajo=np.nan)
               .rename(columns={"puntaje_global": "puntaje"})[["anio", "id_colegio", "id_area", "puntaje", "es_nivel_bajo"]],
]).merge(colegio, on="id_colegio")
resultados = pd.concat([resultados, resultados.assign(zona="TOTAL")])
resultados["es_nivel_bajo"] = resultados["es_nivel_bajo"].astype(float)

claves = ["anio", "cod_depto", "zona", "id_area"]
resumen = (resultados.groupby([*claves, "naturaleza"])
           .agg(n=("puntaje", "size"), prom=("puntaje", "mean"), pct_bajo=("es_nivel_bajo", "mean"))
           .unstack("naturaleza"))
agg = pd.DataFrame({
    "n_oficial": resumen[("n", "OFICIAL")].fillna(0).astype(int),
    "n_no_oficial": resumen[("n", "NO OFICIAL")].fillna(0).astype(int),
    "prom_oficial": resumen[("prom", "OFICIAL")].round(2),
    "prom_no_oficial": resumen[("prom", "NO OFICIAL")].round(2),
}).reset_index()
agg["brecha"] = (agg["prom_no_oficial"] - agg["prom_oficial"]).round(2)
agg["pct_bajo_oficial"] = (resumen[("pct_bajo", "OFICIAL")] * 100).round(2).values
agg["pct_bajo_no_oficial"] = (resumen[("pct_bajo", "NO OFICIAL")] * 100).round(2).values
guardar(agg.sort_values(claves), "agg_brecha")

# --- Verificaciones -----------------------------------------------------------
print("\nVerificaciones:")
for tabla, columna, dim, llave in [
    (fact_global, "id_colegio", dim_colegio, "id_colegio"),
    (fact_global, "id_hogar", dim_hogar, "id_hogar"),
    (fact_area, "id_nivel", dim_nivel, "id_nivel"),
    (dim_colegio, "cod_mpio", dim_municipio, "cod_mpio"),
    (agg, "cod_depto", dim_departamento, "cod_depto"),
]:
    assert tabla[columna].isin(dim[llave]).all(), f"{columna} sin correspondencia en su dimensión"
print("- Todas las llaves foráneas tienen correspondencia en su dimensión.")

nombre_nivel = dim_nivel.set_index("id_nivel")["nivel"]
publicados = [("2020, cuatro áreas y inglés", saber_2020, AREAS[:-1]),
              ("2019 a 2022, inglés", pd.read_csv(ENTRADA, dtype=str, keep_default_na=False,
                                                   usecols=["ESTU_CONSECUTIVO", "DESEMP_INGLES"]), AREAS[4:5])]
for etiqueta, base, areas in publicados:
    total = iguales = 0
    for id_area, _, _, desemp, _ in areas:
        x = fact_area[fact_area["id_area"] == id_area].merge(
            base[["ESTU_CONSECUTIVO", desemp]], left_on="estu_consecutivo", right_on="ESTU_CONSECUTIVO")
        total += len(x)
        iguales += (x["id_nivel"].map(nombre_nivel) == x[desemp]).sum()
    print(f"- Nivel asignado igual al publicado por el ICFES ({etiqueta}): {iguales:,} de {total:,} ({iguales / total:.2%}).")

directo = fact_global.merge(colegio, on="id_colegio").groupby(["anio", "naturaleza"])["puntaje_global"].mean().unstack()
print("- Brecha nacional del puntaje global (directo desde fact_resultado_global): "
      + ", ".join(f"{anio}: {fila['NO OFICIAL'] - fila['OFICIAL']:.1f}" for anio, fila in directo.iterrows()))
